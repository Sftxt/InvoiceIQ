import { useRef, useState, type DragEvent } from 'react'
import { CheckCircle2, FileText, LoaderCircle, RotateCcw, Trash2, UploadCloud } from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'
import { PageHeading } from '../components/ui/Primitives'
import { useInvoices } from '../context/useInvoices'
import type { Invoice } from '../types/invoice'
import { formatFileSize, validateInvoiceFile } from '../utils/validation'

export function UploadInvoice() {
  const inputRef = useRef<HTMLInputElement>(null)
  const navigate = useNavigate()
  const { uploadInvoice } = useInvoices()
  const [file, setFile] = useState<File | null>(null)
  const [dragging, setDragging] = useState(false)
  const [progress, setProgress] = useState(0)
  const [uploading, setUploading] = useState(false)
  const [createdInvoice, setCreatedInvoice] = useState<Invoice | null>(null)
  const [error, setError] = useState('')

  function chooseFile(nextFile: File | undefined) {
    if (!nextFile) return
    const validationError = validateInvoiceFile(nextFile)
    setCreatedInvoice(null)
    if (validationError) {
      setError(validationError)
      setFile(null)
      return
    }
    setError('')
    setFile(nextFile)
  }

  function onDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault()
    setDragging(false)
    chooseFile(event.dataTransfer.files[0])
  }

  async function processFile() {
    if (!file || uploading) return
    setError('')
    setUploading(true)
    setProgress(0)
    try {
      for (const step of [18, 42, 67, 88, 100]) {
        await new Promise((resolve) => window.setTimeout(resolve, 180))
        setProgress(step)
      }
      const invoice = await uploadInvoice(file)
      setCreatedInvoice(invoice)
      setFile(null)
      if (inputRef.current) inputRef.current.value = ''
      window.setTimeout(() => navigate(`/invoices/${invoice.id}`), 700)
    } catch (error) {
      setError(error instanceof Error ? error.message : 'The file could not be prepared for review. Try selecting it again.')
    } finally {
      setUploading(false)
    }
  }

  return (
    <>
      <PageHeading title="Upload invoice" subtitle="Add a document to create a review record." />
      <div className="upload-layout">
        <section className="panel">
          <div className="panel-header"><div><h2>Invoice document</h2><p>PDF, PNG, JPG, TIFF, XLSX, XLS, or CSV</p></div></div>
          <div className="panel-body">
            {createdInvoice ? (
              <div className="success-callout" role="status"><CheckCircle2 />
                <span>Review record created for <strong>{createdInvoice.fileName}</strong>. Uploaded content is shown in this session; the extraction fields remain empty until you enter values.<br /><Link className="table-action" to={`/invoices/${createdInvoice.id}`}>Open review</Link></span>
              </div>
            ) : (
              <div className={`upload-drop ${dragging ? 'dragging' : ''}`} onDragOver={(event) => { event.preventDefault(); setDragging(true) }} onDragLeave={() => setDragging(false)} onDrop={onDrop}>
                <div>
                  <span className="upload-icon"><UploadCloud /></span>
                  <h2>Drop your invoice here</h2>
                  <p>PDF, PNG, JPG, TIFF, XLSX, XLS, or CSV files are supported</p>
                  <button className="button" type="button" onClick={() => inputRef.current?.click()} disabled={uploading}>Browse files</button>
                  <input ref={inputRef} hidden type="file" accept=".pdf,.png,.jpg,.jpeg,.tif,.tiff,.xlsx,.xls,.csv,application/pdf,image/png,image/jpeg,image/tiff,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,application/vnd.ms-excel,text/csv" aria-label="Choose an invoice file" onChange={(event) => chooseFile(event.target.files?.[0])} />
                </div>
              </div>
            )}
            {error && <p className="error-text" role="alert">{error}</p>}
            {file && !createdInvoice && (
              <div className="file-selected" style={{ marginTop: 13 }}>
                <FileText />
                <div style={{ minWidth: 0, flex: 1 }}><strong>{file.name}</strong><span>{formatFileSize(file.size)}</span></div>
                <button className="icon-button" type="button" aria-label="Remove selected file" disabled={uploading} onClick={() => { setFile(null); setError(''); if (inputRef.current) inputRef.current.value = '' }}><Trash2 /></button>
              </div>
            )}
            {uploading && <div style={{ marginTop: 18 }}><div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 7, color: '#728096', fontSize: 10 }}><span>Preparing review record</span><span>{progress}%</span></div><div className="progress-track" role="progressbar" aria-valuenow={progress} aria-valuemin={0} aria-valuemax={100}><div className="progress-bar" style={{ width: `${progress}%` }} /></div></div>}
            {file && !createdInvoice && <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: 16 }}><button className="button button-primary" type="button" disabled={uploading} onClick={processFile}>{uploading ? <><LoaderCircle className="spin" /> Preparing...</> : <><UploadCloud /> Create review record</>}</button></div>}
            {createdInvoice && <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: 13 }}><button className="button" type="button" onClick={() => { setCreatedInvoice(null); setProgress(0) }}><RotateCcw /> Upload another</button></div>}
          </div>
        </section>
        <aside className="panel">
          <div className="panel-header"><h2>Upload guidance</h2></div>
          <div className="panel-body upload-side-note">
            <strong>Documents are processed securely.</strong> Uploaded files are sent through the configured OCR and extraction workflow.
            <div className="upload-tips">
              <span className="upload-tip"><CheckCircle2 /> Use a clear, complete document for the best extraction.</span>
              <span className="upload-tip"><CheckCircle2 /> Review missing or low-confidence fields before approval.</span>
              <span className="upload-tip"><CheckCircle2 /> Supported files are stored and managed through the InvoiceIQ API.</span>
            </div>
          </div>
        </aside>
      </div>
    </>
  )
}