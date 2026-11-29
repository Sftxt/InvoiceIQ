import type { Invoice, InvoiceData } from '../types/invoice'

const sampleData: InvoiceData = {
  invoice_number: 'INV-2026-1042',
  invoice_date: '2026-11-20',
  due_date: null,
  supplier_name: 'Acme Technologies Ltd.',
  supplier_address: null,
  supplier_email: null,
  customer_name: 'Global Solutions BD',
  customer_address: null,
  subtotal: 12500,
  tax: 2250,
  discount: null,
  total: 14750,
  currency: 'BDT',
  payment_terms: null,
  line_items: [
    { description: 'Cloud infrastructure services', quantity: 1, unit_price: 10000, tax_rate: null, amount: 10000 },
    { description: 'Technical support', quantity: 1, unit_price: 2500, tax_rate: null, amount: 2500 },
  ],
}

function makeInvoice(
  id: string,
  data: InvoiceData,
  status: Invoice['status'],
  confidence: Invoice['confidence'] = {},
): Invoice {
  return {
    id,
    status,
    data,
    extractedData: structuredClone(data),
    confidence,
    correctedFields: [],
    fileName: `${data.invoice_number ?? id}.pdf`,
    fileType: 'application/pdf',
    documentData: null,
    source: 'sample',
    approved: status === 'completed',
    updatedAt: new Date().toISOString(),
  }
}

export const mockInvoices: Invoice[] = [
  makeInvoice('inv-1042', sampleData, 'completed', {
    invoice_number: 0.99,
    invoice_date: 0.98,
    supplier_name: 0.96,
    total: 0.99,
  }),
  makeInvoice('inv-1038', {
    ...sampleData,
    invoice_number: 'INV-2026-1038',
    invoice_date: '2026-11-18',
    supplier_name: 'Northstar Office Supplies',
    customer_name: 'Global Solutions BD',
    subtotal: 6840,
    tax: 1026,
    total: 7866,
    line_items: [
      { description: 'Office stationery', quantity: 12, unit_price: 320, tax_rate: null, amount: 3840 },
      { description: 'Printer toner', quantity: 2, unit_price: 1500, tax_rate: null, amount: 3000 },
    ],
  }, 'needs_review', { invoice_number: 0.96, supplier_name: 0.72 }),
  makeInvoice('inv-1036', {
    ...sampleData,
    invoice_number: 'INV-2026-1036',
    invoice_date: '2026-11-17',
    supplier_name: 'Meridian Logistics',
    customer_name: 'Global Solutions BD',
    subtotal: 42000,
    tax: 0,
    total: 42000,
    currency: 'USD',
    line_items: [{ description: 'Freight and handling', quantity: 1, unit_price: 42000, tax_rate: null, amount: 42000 }],
  }, 'processing'),
  makeInvoice('inv-1031', {
    ...sampleData,
    invoice_number: 'INV-2026-1031',
    invoice_date: '2026-11-14',
    supplier_name: 'Beacon Creative Studio',
    customer_name: 'Global Solutions BD',
    subtotal: 1800,
    tax: null,
    total: null,
    currency: 'EUR',
    line_items: [{ description: 'Brand design package', quantity: 1, unit_price: 1800, tax_rate: null, amount: 1800 }],
  }, 'failed'),
  makeInvoice('inv-1027', {
    ...sampleData,
    invoice_number: 'INV-2026-1027',
    invoice_date: '2026-11-11',
    supplier_name: 'Apex Cloud Services',
    customer_name: 'Global Solutions BD',
    subtotal: 9600,
    tax: 1728,
    total: 11328,
    line_items: [{ description: 'Managed hosting - November', quantity: 1, unit_price: 9600, tax_rate: null, amount: 9600 }],
  }, 'completed'),
]