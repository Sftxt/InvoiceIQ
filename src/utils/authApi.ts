import { apiUrl } from './apiBase'

export interface AuthUser {
  id: string
  email: string
  role: 'reviewer' | 'admin'
  is_active: boolean
  created_at: string
}

interface AuthResponse {
  access_token: string
  token_type: string
  user: AuthUser
}

const TOKEN_KEY = 'invoiceiq.accessToken'

export function getAccessToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

export function setAccessToken(token: string): void {
  localStorage.setItem(TOKEN_KEY, token)
}

export function clearAccessToken(): void {
  localStorage.removeItem(TOKEN_KEY)
}

export function authHeaders(json = false): HeadersInit {
  const token = getAccessToken()
  return {
    ...(json ? { 'Content-Type': 'application/json' } : {}),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  }
}

async function parseAuthResponse(response: Response): Promise<AuthResponse> {
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    const detail = body?.detail
    throw new Error(typeof detail === 'string' ? detail : 'Authentication request failed')
  }
  return response.json()
}

export async function login(email: string, password: string): Promise<AuthResponse> {
  const response = await fetch(apiUrl('/api/auth/login'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  })
  return parseAuthResponse(response)
}

export async function register(email: string, password: string): Promise<AuthResponse> {
  const response = await fetch(apiUrl('/api/auth/register'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  })
  return parseAuthResponse(response)
}

export async function getCurrentUser(): Promise<AuthUser> {
  const response = await fetch(apiUrl('/api/auth/me'), { headers: authHeaders() })
  if (!response.ok) throw new Error('Session is no longer valid')
  return response.json()
}
