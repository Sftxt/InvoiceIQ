import type { InvoiceData } from '../types/invoice'

export function formatInvoiceJson(data: InvoiceData): string {
  return JSON.stringify({
    invoice_number: data.invoice_number,
    invoice_date: data.invoice_date,
    due_date: data.due_date,
    supplier_name: data.supplier_name,
    supplier_address: data.supplier_address,
    supplier_email: data.supplier_email,
    customer_name: data.customer_name,
    customer_address: data.customer_address,
    subtotal: data.subtotal,
    tax: data.tax,
    discount: data.discount,
    total: data.total,
    currency: data.currency,
    payment_terms: data.payment_terms,
    line_items: data.line_items.map((item) => ({
      description: item.description,
      quantity: item.quantity,
      unit_price: item.unit_price,
      tax_rate: item.tax_rate,
      amount: item.amount,
    })),
  }, null, 2)
}