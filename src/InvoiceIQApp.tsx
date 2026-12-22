import { Navigate, Outlet, Route, Routes, useLocation } from 'react-router-dom'
import { AppShell } from './components/layout/AppShell'
import { AuthProvider } from './context/AuthContext'
import { useAuth } from './context/useAuth'
import { InvoiceProvider } from './context/InvoiceContext'
import { useInvoices } from './context/useInvoices'
import { Dashboard } from './pages/Dashboard'
import { InvoiceHistory } from './pages/InvoiceHistory'
import { InvoiceReview } from './pages/InvoiceReview'
import { UploadInvoice } from './pages/UploadInvoice'
import { Login } from './pages/Login'
import { Settings } from './pages/Settings'

function DefaultReviewRoute() {
  const { invoices } = useInvoices()
  const selected = invoices.find((invoice) => invoice.status === 'needs_review') ?? invoices[0]
  return selected ? <Navigate to={`/invoices/${selected.id}`} replace /> : <Navigate to="/upload" replace />
}

function ProtectedRoutes() {
  const { user, loading } = useAuth()
  const location = useLocation()
  if (loading) return <main className="page-content">Loading session...</main>
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />
  return <AppShell><Outlet /></AppShell>
}


function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route element={<ProtectedRoutes />}>
        <Route path="/" element={<Dashboard />} />
        <Route path="/upload" element={<UploadInvoice />} />
        <Route path="/review" element={<DefaultReviewRoute />} />
        <Route path="/invoices/:invoiceId" element={<InvoiceReview />} />
        <Route path="/history" element={<InvoiceHistory />} />
        <Route path="/settings" element={<Settings />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  )
}

export default function InvoiceIQApp() {
  return <AuthProvider><InvoiceProvider><AppRoutes /></InvoiceProvider></AuthProvider>
}