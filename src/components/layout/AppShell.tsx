import { useState, type ReactNode, type FormEvent } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { Bell, ChevronDown, ClipboardList, FileClock, FilePlus2, FileText, LayoutDashboard, LogOut, Search, Settings as SettingsIcon, ShieldCheck } from 'lucide-react'
import { useAuth } from '../../context/useAuth'

const navigation = [
  { label: 'Dashboard', to: '/', icon: LayoutDashboard, key: 'dashboard' },
  { label: 'Upload Invoice', to: '/upload', icon: FilePlus2, key: 'upload' },
  { label: 'Invoice Review', to: '/review', icon: ClipboardList, key: 'review' },
  { label: 'Invoice History', to: '/history', icon: FileClock, key: 'history' },
  { label: 'Settings', to: '/settings', icon: SettingsIcon, key: 'settings' },
]

export function AppShell({ children }: { children: ReactNode }) {
  const location = useLocation()
  const navigate = useNavigate()
  const { user, logout } = useAuth()
  const [search, setSearch] = useState('')
  const [menu, setMenu] = useState<'profile' | 'notifications' | null>(null)
  const activeKey = location.pathname === '/' ? 'dashboard'
    : location.pathname.startsWith('/upload') ? 'upload'
      : location.pathname.startsWith('/invoices') || location.pathname.startsWith('/review') ? 'review'
        : location.pathname.startsWith('/history') ? 'history'
          : location.pathname.startsWith('/settings') ? 'settings' : 'dashboard'

  function submitSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const params = new URLSearchParams()
    if (search.trim()) params.set('search', search.trim())
    navigate(`/history${params.size ? `?${params}` : ''}`)
  }

  return (
    <div className="app-shell">
      <aside className="sidebar" aria-label="Main navigation">
        <Link className="brand" to="/" aria-label="InvoiceIQ dashboard">
          <span className="brand-mark"><FileText /></span><span className="brand-name">InvoiceIQ</span>
        </Link>
        <div className="side-label">Workspace</div>
        <nav className="nav-list">
          {navigation.map(({ label, to, icon: Icon, key }) => (
            <Link key={to} to={to} className={`nav-link ${activeKey === key ? 'active' : ''}`} aria-label={label} title={label}>
              <Icon aria-hidden="true" /><span>{label}</span>
            </Link>
          ))}
        </nav>
        <div className="sidebar-footer">
          <div className="workspace-card"><span className="workspace-card-icon"><ShieldCheck /></span><span><strong>Secure workspace</strong><span>Invoice operations</span></span></div>
        </div>
      </aside>

      <div className="main-column">
        <header className="topbar">
          <div className="topbar-left">
            <span className="topbar-title">Invoice operations</span>
          </div>
          <div className="topbar-right">
            <form className="search-wrap" role="search" onSubmit={submitSearch}>
              <Search aria-hidden="true" />
              <input className="search-input" aria-label="Search invoices" placeholder="Search invoices..." value={search} onChange={(event) => setSearch(event.target.value)} />
            </form>
            <div className="popover-anchor">
              <button className="icon-button notification-button" type="button" aria-label="Notifications" aria-expanded={menu === 'notifications'} onClick={() => setMenu(menu === 'notifications' ? null : 'notifications')}><Bell /></button>
              {menu === 'notifications' && <div className="popover"><p className="popover-title">Notifications</p><p className="popover-text">You’re all caught up. New review alerts will appear here.</p></div>}
            </div>
            <div className="profile-wrap">
              <button className="profile-button" type="button" aria-label="Open profile menu" aria-expanded={menu === 'profile'} onClick={() => setMenu(menu === 'profile' ? null : 'profile')}>
                <span className="avatar">{(user?.email ?? 'U').slice(0, 2).toUpperCase()}</span><span className="profile-copy"><strong>{user?.email ?? 'Account'}</strong><span>{user?.role === 'admin' ? 'Workspace admin' : 'Invoice reviewer'}</span></span><ChevronDown size={13} color="#8793a6" />
              </button>
              {menu === 'profile' && <div className="popover">
                <p className="popover-title">{user?.email ?? 'Account'}</p>
                <div className="popover-actions">
                  <Link className="popover-link" to="/settings" onClick={() => setMenu(null)}><SettingsIcon /> Profile & settings</Link>
                  <button className="popover-link" type="button" onClick={() => { logout(); navigate('/login', { replace: true }) }}><LogOut /> Sign out</button>
                </div>
              </div>}
            </div>
          </div>
        </header>
        <main className="page-content">{children}</main>
      </div>
    </div>
  )
}