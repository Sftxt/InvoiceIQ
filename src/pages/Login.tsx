import { useState, type FormEvent } from 'react'
import { Navigate, useLocation } from 'react-router-dom'
import { useAuth } from '../context/useAuth'
import { ArrowRight, FileText, ShieldCheck } from 'lucide-react'

export function Login() {
  const { user, login, register } = useAuth()
  const location = useLocation()
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  if (user) {
    const destination = typeof location.state === 'object' && location.state !== null && 'from' in location.state
      ? String(location.state.from)
      : '/'
    return <Navigate to={destination} replace />
  }

  async function submit(event: FormEvent) {
    event.preventDefault()
    setError('')
    setSubmitting(true)
    try {
      if (mode === 'login') await login(email, password)
      else await register(email, password)
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Authentication failed')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <main className="login-page">
      <section className="login-feature" aria-label="InvoiceIQ workspace overview">
        <div className="brand"><span className="brand-mark"><FileText /></span><span>InvoiceIQ</span></div>
        <div className="login-feature-copy">
          <h2>Invoice operations, brought into focus.</h2>
          <p>Upload, extract, review and approve financial documents from one secure workspace.</p>
          <div className="login-proof">
            <div className="proof-item"><strong>Smart</strong><span>Field extraction</span></div>
            <div className="proof-item"><strong>Secure</strong><span>Role-based access</span></div>
            <div className="proof-item"><strong>Fast</strong><span>Review workflow</span></div>
          </div>
        </div>
        <div className="login-feature-footer"><ShieldCheck size={14} style={{ verticalAlign: 'middle', marginRight: 7 }} /> Protected financial workspace</div>
      </section>
      <section className="login-auth" aria-label="InvoiceIQ authentication">
        <div className="login-panel">
          <div className="eyebrow">InvoiceIQ workspace</div>
          <h1>{mode === 'login' ? 'Welcome back' : 'Create your account'}</h1>
          <p>{mode === 'login' ? 'Sign in to continue to your invoice dashboard.' : 'Create a reviewer account for this workspace.'}</p>
          <form onSubmit={submit}>
            <label>Email address<input type="email" autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} required /></label>
            <label>Password<input type="password" autoComplete={mode === 'login' ? 'current-password' : 'new-password'} value={password} onChange={(event) => setPassword(event.target.value)} minLength={mode === 'register' ? 12 : 1} required /></label>
            {error && <p className="error-text" role="alert">{error}</p>}
            <button className="button button-primary" type="submit" disabled={submitting}>{submitting ? 'Please wait...' : mode === 'login' ? 'Sign in' : 'Create account'} {!submitting && <ArrowRight />}</button>
          </form>
          <button className="login-switch" type="button" onClick={() => setMode(mode === 'login' ? 'register' : 'login')}>
            {mode === 'login' ? <>New to InvoiceIQ? <strong>Create an account</strong></> : <>Already have an account? <strong>Sign in</strong></>}
          </button>
        </div>
      </section>
    </main>
  )
}
