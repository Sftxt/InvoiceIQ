import { useContext } from 'react'
import { InvoiceContext } from './state'

export function useInvoices() {
  const context = useContext(InvoiceContext)
  if (!context) throw new Error('useInvoices must be used within InvoiceProvider')
  return context
}