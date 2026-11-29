import { ArrowUpRight } from 'lucide-react'
import { Link } from 'react-router-dom'
import type { Invoice } from '../../types/invoice'
import { formatDate, formatMoney } from '../../utils/format'
import { StatusBadge } from '../ui/Primitives'

export function InvoiceTable({ invoices }: { invoices: Invoice[] }) {
  if (!invoices.length) return <div className="empty-state">No invoices match these filters.</div>

  return (
    <div className="table-scroll">
      <table className="data-table">
        <thead><tr>
          <th>Invoice number</th><th>Supplier</th><th>Invoice date</th><th>Total amount</th><th>Currency</th><th>Status</th><th>Action</th>
        </tr></thead>
        <tbody>
          {invoices.map((invoice) => (
            <tr key={invoice.id}>
              <td><Link className="invoice-link" to={`/invoices/${invoice.id}`}>{invoice.data.invoice_number ?? '—'}</Link></td>
              <td className="supplier-cell">{invoice.data.supplier_name ?? 'Unknown supplier'}</td>
              <td>{formatDate(invoice.data.invoice_date)}</td>
              <td>{formatMoney(invoice.data.total, invoice.data.currency)}</td>
              <td className="mono">{invoice.data.currency ?? '—'}</td>
              <td><StatusBadge status={invoice.status} /></td>
              <td><Link className="table-action" to={`/invoices/${invoice.id}`}>View <ArrowUpRight /></Link></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}