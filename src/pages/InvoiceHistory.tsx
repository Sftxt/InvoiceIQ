import { useMemo, useState } from 'react'
import { Search } from 'lucide-react'
import { useSearchParams } from 'react-router-dom'
import { InvoiceTable } from '../components/invoice/InvoiceTable'
import { PageHeading } from '../components/ui/Primitives'
import { useInvoices } from '../context/useInvoices'
import type { InvoiceStatus } from '../types/invoice'

type SortOrder = 'date-desc' | 'date-asc' | 'amount-desc' | 'amount-asc'

export function InvoiceHistory() {
  const { invoices, apiLoading, apiError } = useInvoices()
  const [searchParams] = useSearchParams()
  const urlSearch = searchParams.get('search') ?? ''
  const [searchState, setSearchState] = useState(() => ({ url: urlSearch, value: urlSearch }))
  const search = searchState.url === urlSearch ? searchState.value : urlSearch
  const [status, setStatus] = useState<InvoiceStatus | 'all'>('all')
  const [date, setDate] = useState('')
  const [sort, setSort] = useState<SortOrder>('date-desc')

  const filtered = useMemo(() => invoices
    .filter((invoice) => {
      const needle = search.trim().toLowerCase()
      const matchesSearch = !needle || [invoice.data.invoice_number, invoice.data.supplier_name]
        .some((value) => value?.toLowerCase().includes(needle))
      return matchesSearch && (status === 'all' || invoice.status === status) && (!date || invoice.data.invoice_date === date)
    })
    .sort((a, b) => {
      if (sort.startsWith('date')) {
        const order = (a.data.invoice_date ?? '').localeCompare(b.data.invoice_date ?? '')
        return sort === 'date-desc' ? -order : order
      }
      if (a.data.total === null) return b.data.total === null ? 0 : 1
      if (b.data.total === null) return -1
      const order = a.data.total - b.data.total
      return sort === 'amount-desc' ? -order : order
    }), [invoices, search, status, date, sort])

  return (
    <>
      <PageHeading title="Invoice history" subtitle="Search, filter, and review all invoice records." />
      <section className="panel">
        <div className="panel-header history-header">
          <div><h2>All invoices</h2><p>{filtered.length} {filtered.length === 1 ? 'record' : 'records'}</p></div>
          <div className="history-controls">
            <label className="history-search"><Search /><input aria-label="Search by invoice number or supplier" placeholder="Invoice number or supplier" value={search} onChange={(event) => setSearchState({ url: urlSearch, value: event.target.value })} /></label>
            <select className="filter-select" aria-label="Filter by status" value={status} onChange={(event) => setStatus(event.target.value as InvoiceStatus | 'all')}>
              <option value="all">All statuses</option><option value="completed">Completed</option><option value="needs_review">Needs Review</option><option value="processing">Processing</option><option value="failed">Failed</option>
            </select>
            <input className="filter-date" aria-label="Filter by invoice date" type="date" value={date} onChange={(event) => setDate(event.target.value)} />
            <select className="filter-select" aria-label="Sort invoices" value={sort} onChange={(event) => setSort(event.target.value as SortOrder)}>
              <option value="date-desc">Newest date</option><option value="date-asc">Oldest date</option><option value="amount-desc">Amount: high to low</option><option value="amount-asc">Amount: low to high</option>
            </select>
          </div>
        </div>
        {apiLoading ? <p className="empty-line-items">Loading invoices...</p> : apiError ? <p className="error-text" role="alert">{apiError}</p> : filtered.length === 0 ? <p className="empty-line-items">No invoices match this view.</p> : <InvoiceTable invoices={filtered} />}
      </section>
    </>
  )
}