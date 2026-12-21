import type { Invoice, InvoiceData, InvoiceStatus } from '../types/invoice'
import { authHeaders } from './authApi'
import { apiUrl } from './apiBase'

interface ApiInvoiceResponse {
  id: string
  status: InvoiceStatus
  document_id: string | null
  approved: boolean
  updated_at: string
  data: {
    invoice_number: string | null
    invoice_date: string | null
    due_date: string | null
    supplier_name: string | null
    supplier_address: string | null
    supplier_email: string | null
    customer_name: string | null
    customer_address: string | null
    subtotal: number | string | null
    tax: number | string | null
    discount: number | string | null
    total: number | string | null
    currency: string | null
    payment_terms: string | null
    line_items: Array<{
      description: string | null
      quantity: number | string | null
      unit_price: number | string | null
      tax_rate: number | string | null
      amount: number | string | null
    }>
  }
  metadata: {
    confidence: Record<string, number>
    corrected_fields: string[]
  } | null
}

interface ApiListResponse {
  items: ApiInvoiceResponse[]
  total: number
  page: number
  page_size: number
}

function optionalNumber(value: number | string | null): number | null {
  if (value === null || value === '') return null
  const parsed = typeof value === 'number' ? value : Number(value)
  return Number.isFinite(parsed) ? parsed : null
}

export function mapApiInvoice(response: ApiInvoiceResponse): Invoice {
  const data: InvoiceData = {
    invoice_number: response.data.invoice_number,
    invoice_date: response.data.invoice_date,
    due_date: response.data.due_date,
    supplier_name: response.data.supplier_name,
    supplier_address: response.data.supplier_address,
    supplier_email: response.data.supplier_email,
    customer_name: response.data.customer_name,
    customer_address: response.data.customer_address,
    subtotal: optionalNumber(response.data.subtotal),
    tax: optionalNumber(response.data.tax),
    discount: optionalNumber(response.data.discount),
    total: optionalNumber(response.data.total),
    currency: response.data.currency,
    payment_terms: response.data.payment_terms,
    line_items: (response.data.line_items ?? []).map((item) => ({
      description: item.description,
      quantity: optionalNumber(item.quantity),
      unit_price: optionalNumber(item.unit_price),
      tax_rate: optionalNumber(item.tax_rate),
      amount: optionalNumber(item.amount),
    })),
  }

  return {
    id: response.id,
    status: response.status,
    data: structuredClone(data),
    extractedData: structuredClone(data),
    confidence: response.metadata?.confidence ?? {},
    correctedFields: response.metadata?.corrected_fields ?? [],
    fileName: null,
    fileType: null,
    documentData: null,
    source: 'upload',
    approved: response.approved,
    updatedAt: response.updated_at,
  }
}

async function parseResponse(response: Response) {
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    const detail = body && typeof body.detail === 'string' ? body.detail : `Request failed (${response.status})`
    throw new Error(detail)
  }
  return response.json()
}

export async function listApiInvoices(): Promise<Invoice[]> {
  const body = await parseResponse(await fetch(apiUrl('/api/invoices?page=1&page_size=100'), { headers: authHeaders() })) as ApiListResponse
  return body.items.map(mapApiInvoice)
}

export async function getApiInvoice(id: string): Promise<Invoice> {
  const body = await parseResponse(await fetch(apiUrl(`/api/invoices/${id}`), { headers: authHeaders() })) as ApiInvoiceResponse
  return mapApiInvoice(body)
}

export async function uploadApiInvoice(file: File): Promise<Invoice> {
  const form = new FormData()
  form.append('file', file)
  const upload = await parseResponse(await fetch(apiUrl('/api/invoices/upload'), { method: 'POST', headers: authHeaders(), body: form })) as { document_id: string }
  return getApiInvoice(upload.document_id)
}

export async function updateApiInvoice(id: string, data: InvoiceData, correctedFields: string[]): Promise<Invoice> {
  const body = await parseResponse(await fetch(apiUrl(`/api/invoices/${id}`), {
    method: 'PATCH',
    headers: authHeaders(true),
    body: JSON.stringify({ data, corrected_fields: correctedFields }),
  })) as ApiInvoiceResponse
  return mapApiInvoice(body)
}

export async function getApiInvoiceDocumentPreview(id: string, page = 1): Promise<Blob> {
  const response = await fetch(apiUrl(`/api/invoices/${id}/document/preview?page=${page}`), { headers: authHeaders() })
  if (!response.ok) throw new Error('Could not load invoice document preview')
  return response.blob()
}

export async function getApiInvoiceDocument(id: string): Promise<Blob> {
  const response = await fetch(apiUrl(`/api/invoices/${id}/document`), { headers: authHeaders() })
  if (!response.ok) throw new Error('Could not load invoice document')
  return response.blob()
}

export async function approveApiInvoice(id: string, data: InvoiceData, correctedFields: string[]): Promise<Invoice> {
  const body = await parseResponse(await fetch(apiUrl(`/api/invoices/${id}/approve`), {
    method: 'POST',
    headers: authHeaders(true),
    body: JSON.stringify({ data, corrected_fields: correctedFields }),
  })) as ApiInvoiceResponse
  return mapApiInvoice(body)
}
