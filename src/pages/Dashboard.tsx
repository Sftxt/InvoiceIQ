import { useMemo } from 'react'
import { ArrowRight, CheckCheck, CircleAlert, FileCheck2, FileText, Plus, TrendingUp } from 'lucide-react'
import { Link } from 'react-router-dom'
import { InvoiceTable } from '../components/invoice/InvoiceTable'
import { PageHeading } from '../components/ui/Primitives'
import { useInvoices } from '../context/useInvoices'
import { formatDate } from '../utils/format'

export function Dashboard() {
  const { invoices, apiLoading, apiError } = useInvoices()
  const metrics = useMemo(() => ({
    processed: invoices.length,
    completed: invoices.filter((invoice) => invoice.status === 'completed').length,
    review: invoices.filter((invoice) => invoice.status === 'needs_review').length,
    failed: invoices.filter((invoice) => invoice.status === 'failed').length,
  }), [invoices])
  const recent = [...invoices].sort((a, b) => (b.data.invoice_date ?? '').localeCompare(a.data.invoice_date ?? '')).slice(0, 5)
  const pending = invoices.filter((invoice) => invoice.status === 'needs_review')
  const chartValues = useMemo(() => {
    const buckets = Array.from({ length: 7 }, (_, index) => {
      const date = new Date()
      date.setDate(date.getDate() - (6 - index))
      const key = date.toISOString().slice(0, 10)
      return {
        key,
        label: new Intl.DateTimeFormat('en', { weekday: 'short' }).format(date),
        value: invoices.filter((invoice) => (invoice.updatedAt ?? '').slice(0, 10) === key).length,
      }
    })
    return buckets
  }, [invoices])
  const chartMax = Math.max(...chartValues.map((item) => item.value), 1)

  return (
    <>
      <PageHeading
        title="Dashboard"
        subtitle="An overview of your invoice extraction workspace."
        action={<Link className="button button-primary" to="/upload"><Plus /> Upload invoice</Link>}
      />
      <section className="metric-grid" aria-label="Invoice summary">
        <Metric icon={<FileText />} title="Total invoices" value={metrics.processed} caption="Across this workspace" accent="" />
        <Metric icon={<FileCheck2 />} title="Completed" value={metrics.completed} caption="Ready and approved" accent="green" />
        <Metric icon={<CircleAlert />} title="Needs review" value={metrics.review} caption="Check fields and approve" accent="amber" />
        <Metric icon={<CheckCheck />} title="Failed" value={metrics.failed} caption="Manual follow-up required" accent="violet" />
      </section>
      <section className="dashboard-grid">
        <div className="panel chart-panel">
          <div className="panel-header">
            <div><h2>Invoice activity</h2><p>Updated records over the last 7 days</p></div>
            <span className="metric-trend"><TrendingUp /> Live</span>
          </div>
          <div className="chart-wrap" role="img" aria-label="Invoice activity for the last seven days">
            <div className="chart-bars">
              {chartValues.map((item) => (
                <div className="chart-bar-item" key={item.key}>
                  <div className="chart-bar" style={{ height: `${Math.max(8, item.value / chartMax * 150)}px` }} title={`${item.value} updated`} />
                  <span>{item.label}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
        <aside className="panel">
          <div className="panel-header"><div><h2>Review queue</h2><p>{pending.length} awaiting review</p></div></div>
          <div className="queue-list">
          {pending.length ? pending.slice(0, 4).map((invoice) => (
            <Link className="queue-item" key={invoice.id} to={`/invoices/${invoice.id}`}>
              <span className="queue-icon"><CircleAlert /></span>
              <span className="queue-copy"><strong>{invoice.data.invoice_number ?? 'Unnumbered invoice'}</strong><span>{invoice.data.supplier_name ?? 'Supplier missing'} · {formatDate(invoice.data.invoice_date)}</span></span>
              <span className="queue-arrow"><ArrowRight /></span>
            </Link>
          )) : <p className="empty-state">Nothing is waiting for review.</p>}
          </div>
        </aside>
      </section>
      <section className="panel" style={{ marginTop: 18 }}>
        <div className="panel-header">
          <div><h2>Recent invoices</h2><p>Latest records in your workspace</p></div>
          <Link className="table-action" to="/history">View history <ArrowRight /></Link>
        </div>
        {apiLoading ? <p className="loading-state">Loading invoices...</p> : apiError ? <p className="error-text" role="alert" style={{ padding: '20px' }}>{apiError}</p> : <InvoiceTable invoices={recent} />}
      </section>
    </>
  )
}

function Metric({ icon, title, value, caption, accent }: { icon: React.ReactNode; title: string; value: number; caption: string; accent: string }) {
  return (
    <article className="panel metric-card">
      <div className="metric-top"><span>{title}</span><span className={`metric-icon ${accent}`}>{icon}</span></div>
      <div className="metric-value">{value}</div>
      <div className="metric-caption">{caption}</div>
    </article>
  )
}