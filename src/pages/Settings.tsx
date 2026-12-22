import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Check, LogOut, ShieldCheck } from 'lucide-react'
import { PageHeading } from '../components/ui/Primitives'
import { useAuth } from '../context/useAuth'

export function Settings() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [emailAlerts, setEmailAlerts] = useState(() => localStorage.getItem('invoiceiq.settings.emailAlerts') !== 'false')
  const [reviewAlerts, setReviewAlerts] = useState(() => localStorage.getItem('invoiceiq.settings.reviewAlerts') !== 'false')
  const [saved, setSaved] = useState(false)

  function savePreferences() {
    localStorage.setItem('invoiceiq.settings.emailAlerts', String(emailAlerts))
    localStorage.setItem('invoiceiq.settings.reviewAlerts', String(reviewAlerts))
    setSaved(true)
    window.setTimeout(() => setSaved(false), 1800)
  }

  function signOut() {
    logout()
    navigate('/login', { replace: true })
  }

  const initials = (user?.email ?? 'U')
    .split('@')[0]
    .split(/[._-]/)
    .map((part) => part[0])
    .join('')
    .slice(0, 2)
    .toUpperCase()

  return (
    <>
      <PageHeading title="Profile & settings" subtitle="Manage your account and workspace preferences." />
      <div className="settings-grid">
        <aside className="panel panel-body settings-profile">
          <div className="settings-avatar">{initials || 'U'}</div>
          <h2>{user?.email ?? 'InvoiceIQ account'}</h2>
          <p>{user?.role === 'admin' ? 'Workspace administrator' : 'Invoice reviewer'}</p>
          <button className="button button-danger" type="button" onClick={signOut} style={{ marginTop: 18, width: '100%' }}>
            <LogOut /> Sign out
          </button>
        </aside>
        <section className="panel panel-body">
          <div className="settings-section">
            <div className="form-section-title">Account</div>
            <div className="settings-row"><label>Email address</label><span className="settings-value">{user?.email ?? '—'}</span></div>
            <div className="settings-row"><label>Role</label><span className="settings-value">{user?.role === 'admin' ? 'Administrator' : 'Reviewer'}</span></div>
            <div className="settings-row"><label>Account status</label><span className="status status-completed"><span className="status-dot" />Active</span></div>
          </div>
          <div className="settings-section">
            <div className="form-section-title"><span>Workspace preferences</span><ShieldCheck size={15} /></div>
            <div className="settings-row">
              <label htmlFor="email-alerts">Email notifications</label>
              <input id="email-alerts" type="checkbox" checked={emailAlerts} onChange={(event) => setEmailAlerts(event.target.checked)} />
            </div>
            <div className="settings-row">
              <label htmlFor="review-alerts">Review queue alerts</label>
              <input id="review-alerts" type="checkbox" checked={reviewAlerts} onChange={(event) => setReviewAlerts(event.target.checked)} />
            </div>
          </div>
          <div className="settings-actions">
            <button className="button button-primary" type="button" onClick={savePreferences}>
              {saved ? <><Check /> Saved</> : 'Save preferences'}
            </button>
          </div>
        </section>
      </div>
    </>
  )
}
