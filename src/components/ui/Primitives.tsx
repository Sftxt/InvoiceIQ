import { Link } from 'react-router-dom'
import { ArrowRight } from 'lucide-react'
import type { InvoiceStatus } from '../../types/invoice'

const statusLabels: Record<InvoiceStatus, string> = {
  completed: 'Completed',
  needs_review: 'Needs Review',
  processing: 'Processing',
  failed: 'Failed',
}

export function StatusBadge({ status }: { status: InvoiceStatus }) {
  return <span className={`status status-${status}`}><span className="status-dot" />{statusLabels[status]}</span>
}

export function PageHeading({
  title,
  subtitle,
  action,
}: {
  title: string
  subtitle: string
  action?: React.ReactNode
}) {
  return (
    <div className="page-heading">
      <div><h1>{title}</h1><p>{subtitle}</p></div>
      {action}
    </div>
  )
}

export function InvoiceLink({ id, number }: { id: string; number: string | null }) {
  return <Link className="invoice-link" to={`/invoices/${id}`}>{number ?? 'No invoice number'} <ArrowRight size={12} /></Link>
}

export function PageLoading({ label = 'Loading invoice data...' }: { label?: string }) {
  return <div className="loading-state" role="status">{label}</div>
}