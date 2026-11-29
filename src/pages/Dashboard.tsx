import { useMemo } from 'react'
import { ArrowRight, CheckCheck, CircleAlert, FileCheck2, FileText, Plus } from 'lucide-react'
import { Link } from 'react-router-dom'
import { InvoiceTable } from '../components/invoice/InvoiceTable'
import { PageHeading } from '../components/ui/Primitives'
import { useInvoices } from '../context/useInvoices'
import { formatDate } from '../utils/format'

export function Dashboard() {
  const { invoices } = useInvoices()
  const metrics = useMemo(() => ({
    processed: invoices.length,
    completed: invoices.filter((invoice) => invoice.status === 'completed').length,
    review: invoices.filter((invoice) => invoice.status === 'needs_review').length,
    failed: invoices.filter((invoice) => invoice.status === 'failed').length,
  }), [invoices])
  const recent = [...invoices].sort((a, b) => (b.data.invoice_date ?? '').localeCompare(a.data.invoice_date ?? '')).slice(0, 5)
  const pending = invoices.filter((invoice) => invoice.status === 'needs_review')

  return (
    <>
      <PageHeading
        title="Dashboard"
        subtitle="An overview of your invoice extraction workspace."
        action={<Link className="button button-primary" to="/upload"><Plus /> Upload invoice</Link>}
      />
      <section className="metric-grid" aria-label="Invoice summary">
        <Metric icon={<FileText />} title="Total invoices processed" value={metrics.processed} caption="Across this workspace" />
        <Metric icon={<FileCheck2 />} title="Successfully extracted" value={metrics.completed} caption="Ready and approved" />
        <Metric icon={<CircleAlert />} title="Needs review" value={metrics.review} caption="Check fields and approve" />
        <Metric icon={<CheckCheck />} title="Failed extractions" value={metrics.failed} caption="Manual follow-up required" />
      </section>
      <section className="dashboard-lower">
        <div className="panel">
          <div className="panel-header">
            <div><h2>Recent invoices</h2><p>Latest records in your workspace</p></div>
            <Link className="table-action" to="/history">View history <ArrowRight /></Link>
          </div>
          <InvoiceTable invoices={recent} />
        </div>
        <aside className="panel activity-panel">
          <div className="activity-title"><CircleAlert /> Review queue</div>
          {pending.length ? pending.slice(0, 4).map((invoice) => (
            <div className="activity-line" key={invoice.id}>
              <span className="activity-bullet" />
              <span><strong>{invoice.data.invoice_number ?? 'Unnumbered invoice'}</strong><br />{invoice.data.supplier_name ?? 'Supplier missing'} · {formatDate(invoice.data.invoice_date)}</span>
            </div>
          )) : <p className="activity-empty">Nothing is waiting for review.</p>}
          {pending.length > 4 && <Link className="table-action" to="/review">Open review queue <ArrowRight /></Link>}
        </aside>
      </section>
    </>
  )
}

function Metric({ icon, title, value, caption }: { icon: React.ReactNode; title: string; value: number; caption: string }) {
  return (
    <article className="panel metric-card">
      <div className="metric-top"><span>{title}</span><span className="metric-icon">{icon}</span></div>
      <div className="metric-value">{value}</div>
      <div className="metric-caption">{caption}</div>
    </article>
  )
}