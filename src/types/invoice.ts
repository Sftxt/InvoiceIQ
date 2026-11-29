export type InvoiceStatus = 'completed' | 'needs_review' | 'processing' | 'failed'

export interface InvoiceLineItem {
  description: string | null
  quantity: number | null
  unit_price: number | null
  tax_rate: number | null
  amount: number | null
}

export interface InvoiceData {
  invoice_number: string | null
  invoice_date: string | null
  due_date: string | null
  supplier_name: string | null
  supplier_address: string | null
  supplier_email: string | null
  customer_name: string | null
  customer_address: string | null
  subtotal: number | null
  tax: number | null
  discount: number | null
  total: number | null
  currency: string | null
  payment_terms: string | null
  line_items: InvoiceLineItem[]
}

export type InvoiceField = Exclude<keyof InvoiceData, 'line_items'>

export interface Invoice {
  id: string
  status: InvoiceStatus
  data: InvoiceData
  extractedData: InvoiceData
  confidence: Partial<Record<InvoiceField, number>>
  correctedFields: string[]
  fileName: string | null
  fileType: string | null
  documentData: string | null
  source: 'sample' | 'upload'
  approved: boolean
  updatedAt: string
}