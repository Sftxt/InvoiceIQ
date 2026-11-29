import { useEffect, useState } from 'react'
import { Check, CheckCircle2, ChevronLeft, ChevronRight, Copy, FileText, Plus, Save, Trash2, X, ZoomIn, ZoomOut } from 'lucide-react'
import { Link, useParams } from 'react-router-dom'
import { PageHeading, StatusBadge } from '../components/ui/Primitives'
import { useInvoices } from '../context/useInvoices'
import type { Invoice, InvoiceData, InvoiceField, InvoiceLineItem } from '../types/invoice'
import { formatInvoiceJson } from '../utils/invoiceJson'
import { formatDate, formatMoney } from '../utils/format'
import { parseOptionalNumber } from '../utils/validation'
import { getApiInvoiceDocumentPreview } from '../utils/invoiceApi'

export function InvoiceReview() {
  const { invoiceId } = useParams()
  const { invoices } = useInvoices()
  const invoice = invoices.find((item) => item.id === invoiceId)
  if (!invoice) {
    return <><PageHeading title="Invoice not found" subtitle="This record may have been removed from this browser." /><Link className="button" to="/history">Return to history</Link></>
  }
  return <InvoiceReviewEditor key={invoice.id} invoice={invoice} />
}

function InvoiceReviewEditor({ invoice }: { invoice: Invoice }) {
  const { updateInvoice, saveApiInvoice, approveApiInvoice } = useInvoices()
  const [draft, setDraft] = useState<InvoiceData>(() => structuredClone(invoice.data))
  const [correctedFields, setCorrectedFields] = useState<string[]>(() => invoice.correctedFields)
  const [jsonOpen, setJsonOpen] = useState(false)
  const [toast, setToast] = useState('')
  const [saving, setSaving] = useState(false)
  const [approving, setApproving] = useState(false)

  function markCorrected(key: string, value: unknown, original: unknown) {
    setCorrectedFields((current) => {
      const changed = JSON.stringify(value) !== JSON.stringify(original)
      return changed ? Array.from(new Set([...current, key])) : current.filter((field) => field !== key)
    })
  }

  function updateField<K extends InvoiceField>(key: K, value: InvoiceData[K]) {
    setDraft((current) => ({ ...current, [key]: value }))
    markCorrected(key, value, invoice.extractedData[key])
  }

  function updateLine(index: number, key: keyof InvoiceLineItem, value: string | number | null) {
    const updatedItems = draft.line_items.map((item, itemIndex) => itemIndex === index ? { ...item, [key]: value } : item)
    setDraft((current) => ({ ...current, line_items: updatedItems }))
    markCorrected(`line_items.${index}.${key}`, value, invoice.extractedData.line_items[index]?.[key])
  }

  async function saveChanges() {
    if (saving) return
    setSaving(true)
    try {
      if (invoice.source === 'upload') {
        await saveApiInvoice(invoice.id, draft, correctedFields)
        setToast('Changes saved.')
      } else {
        updateInvoice(invoice.id, { data: draft, correctedFields })
        setToast('Changes saved in this browser.')
      }
    } catch (error) {
      setToast(error instanceof Error ? error.message : 'Could not save changes.')
    }
    window.setTimeout(() => setToast(''), 2400)
    setSaving(false)
  }

  async function approveInvoice() {
    if (approving) return
    setApproving(true)
    try {
      if (invoice.source === 'upload') {
        await approveApiInvoice(invoice.id, draft, correctedFields)
        setToast('Invoice approved.')
      } else {
        updateInvoice(invoice.id, { data: draft, correctedFields, status: 'completed', approved: true })
        setToast('Invoice approved.')
      }
    } catch (error) {
      setToast(error instanceof Error ? error.message : 'Could not approve invoice.')
    }
    window.setTimeout(() => setToast(''), 2400)
    setApproving(false)
  }

  async function copyJson() {
    try {
      await navigator.clipboard.writeText(formatInvoiceJson(draft))
      setToast('JSON copied to clipboard.')
    } catch {
      setToast('Clipboard access is unavailable in this browser.')
    }
    window.setTimeout(() => setToast(''), 2400)
  }

  function addLineItem() {
    setDraft((current) => ({ ...current, line_items: [...current.line_items, { description: null, quantity: null, unit_price: null, tax_rate: null, amount: null }] }))
    setCorrectedFields((current) => current.includes('line_items') ? current : [...current, 'line_items'])
  }

  function deleteLineItem(index: number) {
    setDraft((current) => ({ ...current, line_items: current.line_items.filter((_, itemIndex) => itemIndex !== index) }))
    setCorrectedFields((current) => Array.from(new Set([...current, `line_items.${index}`])))
  }

  return (
    <>
      <PageHeading title="Invoice review" subtitle="Compare the document and correct extracted fields before approval." action={<StatusBadge status={invoice.status} />} />
      <div className="review-toolbar">
        <div className="review-meta">{invoice.fileName ?? invoice.data.invoice_number ?? 'Invoice record'}{invoice.source === 'upload' ? ' · Uploaded document' : ' · Sample document'}</div>
        <div className="review-actions">
          <button className="button" type="button" onClick={() => setJsonOpen(true)}><FileText /> View JSON</button>
          <button className="button" type="button" onClick={saveChanges} disabled={saving}><Save /> {saving ? 'Saving...' : 'Save changes'}</button>
          <button className="button button-primary" type="button" onClick={approveInvoice} disabled={approving}><Check /> {approving ? 'Approving...' : 'Approve invoice'}</button>
        </div>
      </div>
      <div className="review-grid">
        <DocumentPreview invoice={invoice} />
        <section className="panel form-panel" aria-label="Extracted invoice information">
          <div className="form-section">
            <div className="form-section-title"><span>Invoice details</span><span className="muted">{correctedFields.length ? `${correctedFields.length} edited` : 'Review extracted values'}</span></div>
            <div className="form-grid">
              <InvoiceFieldInput label="Invoice number" value={draft.invoice_number} original={invoice.extractedData.invoice_number} corrected={correctedFields.includes('invoice_number')} confidence={invoice.confidence.invoice_number} onChange={(value) => updateField('invoice_number', value)} />
              <InvoiceFieldInput label="Invoice date" type="date" value={draft.invoice_date} original={invoice.extractedData.invoice_date} corrected={correctedFields.includes('invoice_date')} confidence={invoice.confidence.invoice_date} onChange={(value) => updateField('invoice_date', value)} />
              <InvoiceFieldInput label="Due date" type="date" value={draft.due_date} original={invoice.extractedData.due_date} corrected={correctedFields.includes('due_date')} confidence={invoice.confidence.due_date} onChange={(value) => updateField('due_date', value)} />
              <InvoiceFieldInput label="Currency" value={draft.currency} original={invoice.extractedData.currency} corrected={correctedFields.includes('currency')} confidence={invoice.confidence.currency} placeholder="ISO 4217 code" onChange={(value) => updateField('currency', value?.toUpperCase() ?? null)} />
            </div>
          </div>
          <div className="form-section">
            <div className="form-section-title">Parties</div>
            <div className="form-grid">
              <InvoiceFieldInput label="Supplier name" value={draft.supplier_name} original={invoice.extractedData.supplier_name} corrected={correctedFields.includes('supplier_name')} confidence={invoice.confidence.supplier_name} onChange={(value) => updateField('supplier_name', value)} />
              <InvoiceFieldInput label="Supplier address" value={draft.supplier_address} original={invoice.extractedData.supplier_address} corrected={correctedFields.includes('supplier_address')} confidence={invoice.confidence.supplier_address} onChange={(value) => updateField('supplier_address', value)} />
              <InvoiceFieldInput label="Supplier email" value={draft.supplier_email} original={invoice.extractedData.supplier_email} corrected={correctedFields.includes('supplier_email')} confidence={invoice.confidence.supplier_email} onChange={(value) => updateField('supplier_email', value)} />
              <InvoiceFieldInput label="Customer name" value={draft.customer_name} original={invoice.extractedData.customer_name} corrected={correctedFields.includes('customer_name')} confidence={invoice.confidence.customer_name} onChange={(value) => updateField('customer_name', value)} />
              <InvoiceFieldInput label="Customer address" value={draft.customer_address} original={invoice.extractedData.customer_address} corrected={correctedFields.includes('customer_address')} confidence={invoice.confidence.customer_address} onChange={(value) => updateField('customer_address', value)} />
            </div>
          </div>
          <div className="form-section">
            <div className="form-section-title">Financial details</div>
            <div className="form-grid">
              <InvoiceFieldInput label="Subtotal" type="number" value={draft.subtotal} original={invoice.extractedData.subtotal} corrected={correctedFields.includes('subtotal')} confidence={invoice.confidence.subtotal} onChange={(value) => updateField('subtotal', parseOptionalNumber(value ?? ''))} />
              <InvoiceFieldInput label="Tax" type="number" value={draft.tax} original={invoice.extractedData.tax} corrected={correctedFields.includes('tax')} confidence={invoice.confidence.tax} onChange={(value) => updateField('tax', parseOptionalNumber(value ?? ''))} />
              <InvoiceFieldInput label="Discount" type="number" value={draft.discount} original={invoice.extractedData.discount} corrected={correctedFields.includes('discount')} confidence={invoice.confidence.discount} onChange={(value) => updateField('discount', parseOptionalNumber(value ?? ''))} />
              <InvoiceFieldInput label="Payment terms" value={draft.payment_terms} original={invoice.extractedData.payment_terms} corrected={correctedFields.includes('payment_terms')} confidence={invoice.confidence.payment_terms} onChange={(value) => updateField('payment_terms', value)} />
              <InvoiceFieldInput label="Total" type="number" value={draft.total} original={invoice.extractedData.total} corrected={correctedFields.includes('total')} confidence={invoice.confidence.total} onChange={(value) => updateField('total', parseOptionalNumber(value ?? ''))} />
            </div>
          </div>
          <div className="form-section">
            <div className="form-section-title line-items-head"><span>Line items</span><button className="button add-item" type="button" onClick={addLineItem}><Plus /> Add line item</button></div>
            {draft.line_items.length ? <div className="table-scroll">
              <table className="line-table">
                <thead><tr><th>Description</th><th>Qty</th><th>Unit price</th><th>Tax rate</th><th>Amount</th><th aria-label="Actions" /></tr></thead>
                <tbody>{draft.line_items.map((item, index) => <tr key={`${invoice.id}-line-${index}`}>
                  <td><input className="description-input" aria-label={`Line item ${index + 1} description`} value={item.description ?? ''} placeholder="Description" onChange={(event) => updateLine(index, 'description', event.target.value || null)} /></td>
                  <td><input aria-label={`Line item ${index + 1} quantity`} type="number" step="any" value={item.quantity ?? ''} placeholder="—" onChange={(event) => updateLine(index, 'quantity', parseOptionalNumber(event.target.value))} /></td>
                  <td><input aria-label={`Line item ${index + 1} unit price`} type="number" step="0.01" value={item.unit_price ?? ''} placeholder="—" onChange={(event) => updateLine(index, 'unit_price', parseOptionalNumber(event.target.value))} /></td>
                  <td><input aria-label={`Line item ${index + 1} tax rate`} type="number" step="0.01" value={item.tax_rate ?? ''} placeholder="—" onChange={(event) => updateLine(index, 'tax_rate', parseOptionalNumber(event.target.value))} /></td>
                  <td><input aria-label={`Line item ${index + 1} amount`} type="number" step="0.01" value={item.amount ?? ''} placeholder="—" onChange={(event) => updateLine(index, 'amount', parseOptionalNumber(event.target.value))} /></td>
                  <td className="delete-cell"><button className="icon-button" type="button" aria-label={`Delete line item ${index + 1}`} onClick={() => deleteLineItem(index)}><Trash2 /></button></td>
                </tr>)}</tbody>
              </table>
            </div> : <div className="empty-line-items">No line items have been entered.</div>}
          </div>
          <div className="review-footer">
            <button className="button" type="button" onClick={saveChanges} disabled={saving}><Save /> {saving ? 'Saving...' : 'Save changes'}</button>
            <button className="button button-primary" type="button" onClick={approveInvoice} disabled={approving}><Check /> {approving ? 'Approving...' : 'Approve invoice'}</button>
          </div>
        </section>
      </div>
      {jsonOpen && <JsonModal value={formatInvoiceJson(draft)} onClose={() => setJsonOpen(false)} onCopy={copyJson} />}
      {toast && <div className="toast" role="status"><CheckCircle2 />{toast}</div>}
    </>
  )
}

function InvoiceFieldInput({
  label,
  value,
  original,
  corrected,
  confidence,
  onChange,
  type = 'text',
  placeholder,
}: {
  label: string
  value: string | number | null
  original: string | number | null
  corrected: boolean
  confidence?: number
  onChange: (value: string | null) => void
  type?: 'text' | 'date' | 'number'
  placeholder?: string
}) {
  const missing = value === null || value === ''
  const confidenceLabel = confidence === undefined ? null : `Confidence ${Math.round(confidence * 100)}%`
  const reviewLabel = confidence !== undefined && confidence < 0.8 ? `Review · ${Math.round(confidence * 100)}%` : null
  return <div className="field">
    <label htmlFor={`field-${label.toLowerCase().replaceAll(' ', '-')}`}>
      <span>{label}</span>
      {corrected ? <span className="field-tag">Edited</span> : missing ? <span className="field-warning">Missing</span> : reviewLabel ? <span className="field-warning">{reviewLabel}</span> : confidenceLabel ? <span className="confidence-tag">{confidenceLabel}</span> : null}
    </label>
    <input
      id={`field-${label.toLowerCase().replaceAll(' ', '-')}`}
      className={missing ? 'is-missing' : ''}
      type={type}
      step={type === 'number' ? '0.01' : undefined}
      value={value ?? ''}
      placeholder={placeholder ?? (original === null ? 'Not provided' : undefined)}
      onChange={(event) => onChange(event.target.value === '' ? null : event.target.value)}
    />
  </div>
}

function DocumentPreview({ invoice }: { invoice: Invoice }) {
  const [zoom, setZoom] = useState(100)
  const [page, setPage] = useState(1)
  const [documentUrl, setDocumentUrl] = useState<string | null>(null)
  const [documentError, setDocumentError] = useState('')

  useEffect(() => {
    if (invoice.source !== 'upload') return
    let active = true
    let createdUrl: string | null = null
    getApiInvoiceDocumentPreview(invoice.id, page)
      .then((blob) => {
        if (!active) return
        createdUrl = URL.createObjectURL(blob)
        setDocumentUrl(createdUrl)
        setDocumentError('')
      })
      .catch((error: unknown) => {
        if (active) setDocumentError(error instanceof Error ? error.message : 'Could not load invoice document')
      })
    return () => {
      active = false
      if (createdUrl) URL.revokeObjectURL(createdUrl)
    }
  }, [invoice.id, invoice.source, page])
  const isPdf = invoice.fileType?.includes('pdf') || invoice.fileName?.toLowerCase().endsWith('.pdf')
  const isImage = invoice.fileType?.startsWith('image/') || /\.(png|jpe?g)$/i.test(invoice.fileName ?? '')

  return <section className="panel document-panel" aria-label="Invoice document preview">
    <div className="document-toolbar">
      <strong>Invoice document</strong>
      <div className="document-controls">
        {isPdf && invoice.source === 'upload' && <><button className="icon-button" type="button" aria-label="Previous PDF page" disabled={page <= 1} onClick={() => setPage((current) => Math.max(1, current - 1))}><ChevronLeft /></button><span>Page {page}</span><button className="icon-button" type="button" aria-label="Next PDF page" onClick={() => setPage((current) => current + 1)}><ChevronRight /></button></>}
        <button className="icon-button" type="button" aria-label="Zoom out" disabled={zoom <= 60} onClick={() => setZoom((current) => Math.max(60, current - 10))}><ZoomOut /></button>
        <span>{zoom}%</span>
        <button className="icon-button" type="button" aria-label="Zoom in" disabled={zoom >= 140} onClick={() => setZoom((current) => Math.min(140, current + 10))}><ZoomIn /></button>
      </div>
    </div>
    <div className="document-canvas">
      {invoice.source === 'upload' && documentUrl ? <div className="document-stage image-stage" style={{ width: 420 * zoom / 100, height: 594 * zoom / 100 }}><img className="uploaded-preview" src={documentUrl} alt="Uploaded invoice document" style={{ width: 420 * zoom / 100, maxWidth: 'none' }} /></div>
        : invoice.documentData && isPdf ? <div className="document-stage" style={{ width: 420 * zoom / 100, height: 580 * zoom / 100 }}><iframe className="pdf-preview" title="Uploaded invoice PDF" src={`${invoice.documentData}#page=${page}`} style={{ transform: `scale(${zoom / 100})` }} /></div>
        : invoice.documentData && isImage ? <div className="document-stage image-stage" style={{ transform: `scale(${zoom / 100})` }}><img className="uploaded-preview" src={invoice.documentData} alt={`Uploaded invoice ${invoice.fileName ?? ''}`} /></div>
          : invoice.source === 'sample' ? <SampleDocument invoice={invoice} zoom={zoom} />
            : <div className="empty-document"><div><FileText /><h3>Document preview unavailable</h3><p>{documentError || 'Loading the uploaded document...'}</p></div></div>}
    </div>
  </section>
}

function SampleDocument({ invoice, zoom }: { invoice: Invoice; zoom: number }) {
  const data = invoice.data
  return <div className="document-stage" style={{ width: 420 * zoom / 100, height: 560 * zoom / 100 }}><article className="document-sheet" style={{ transform: `scale(${zoom / 100})`, width: 420, minHeight: 560 }}>
    <div className="document-brand"><div><h3>{data.supplier_name ?? 'Supplier'}</h3><p>Technology and business services<br />Dhaka, Bangladesh</p></div><div style={{ textAlign: 'right' }}><span className="document-label">Invoice</span><p className="document-small">Original</p></div></div>
    <div className="document-number">{data.invoice_number ?? 'Invoice number'}</div>
    <div className="document-details">
      <div><span className="document-label">Bill to</span><strong>{data.customer_name ?? 'Customer'}</strong><p className="document-small">Finance department</p></div>
      <div><span className="document-label">Invoice date</span><strong>{formatDate(data.invoice_date)}</strong><span className="document-label">Currency</span><strong>{data.currency ?? '—'}</strong></div>
    </div>
    <table className="document-table"><thead><tr><th>Description</th><th>Qty</th><th>Amount</th></tr></thead><tbody>
      {data.line_items.map((item, index) => <tr key={`${invoice.id}-doc-${index}`}><td>{item.description ?? '—'}</td><td>{item.quantity ?? '—'}</td><td>{formatMoney(item.amount, data.currency)}</td></tr>)}
      {!data.line_items.length && <tr><td colSpan={3}>No line items provided</td></tr>}
    </tbody></table>
    <div className="document-total"><div><span>Subtotal</span><span>{formatMoney(data.subtotal, data.currency)}</span></div><div><span>Tax</span><span>{formatMoney(data.tax, data.currency)}</span></div><div><span>Total</span><span>{formatMoney(data.total, data.currency)}</span></div></div>
    <div className="document-footer">Thank you for your business · Please include the invoice number with payment</div>
  </article></div>
}

function JsonModal({ value, onClose, onCopy }: { value: string; onClose: () => void; onCopy: () => void }) {
  return <div className="modal-backdrop" role="presentation" onClick={(event) => { if (event.target === event.currentTarget) onClose() }}>
    <section className="modal" role="dialog" aria-modal="true" aria-labelledby="json-title">
      <div className="modal-head"><h2 id="json-title">Structured invoice JSON</h2><button className="icon-button" type="button" aria-label="Close JSON preview" onClick={onClose}><X /></button></div>
      <pre className="json-pre">{value}</pre>
      <div className="modal-footer"><button className="button button-primary" type="button" onClick={onCopy}><Copy /> Copy JSON</button></div>
    </section>
  </div>
}