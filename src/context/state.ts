import { createContext } from 'react'
import type { Invoice } from '../types/invoice'

export interface InvoiceContextValue {
  invoices: Invoice[]
  apiLoading: boolean
  apiError: string | null
  addInvoice: (invoice: Invoice) => void
  updateInvoice: (id: string, changes: Partial<Invoice>) => void | Promise<void>
  uploadInvoice: (file: File) => Promise<Invoice>
  saveApiInvoice: (id: string, data: Invoice['data'], correctedFields: string[]) => Promise<Invoice>
  approveApiInvoice: (id: string, data: Invoice['data'], correctedFields: string[]) => Promise<Invoice>
}

export const InvoiceContext = createContext<InvoiceContextValue | null>(null)