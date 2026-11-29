import { useEffect, useMemo, useState, type ReactNode } from 'react'
import { clearAccessToken, getAccessToken, getCurrentUser, login, register, setAccessToken, type AuthUser } from '../utils/authApi'
import { AuthContext, type AuthContextValue } from './authState'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null)
  const [loading, setLoading] = useState(() => Boolean(getAccessToken()))

  useEffect(() => {
    if (!getAccessToken()) return

    getCurrentUser()
      .then(setUser)
      .catch(() => clearAccessToken())
      .finally(() => setLoading(false))
  }, [])

  const value = useMemo<AuthContextValue>(() => ({
    user,
    loading,
    login: async (email, password) => {
      const response = await login(email, password)
      setAccessToken(response.access_token)
      setUser(response.user)
    },
    register: async (email, password) => {
      const response = await register(email, password)
      setAccessToken(response.access_token)
      setUser(response.user)
    },
    logout: () => {
      clearAccessToken()
      setUser(null)
    },
  }), [user, loading])

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

