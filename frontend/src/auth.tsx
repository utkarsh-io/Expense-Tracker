import { createContext, type ReactNode, useContext, useEffect, useMemo, useState } from 'react'
import { Navigate, useLocation } from 'react-router-dom'
import { api, setAccessToken, type User } from './api'

type AuthContextValue = {
  user: User | null
  loading: boolean
  login: (email: string, password: string) => Promise<void>
  googleLogin: (credential: string) => Promise<void>
  register: (displayName: string, email: string, password: string) => Promise<void>
  logout: () => Promise<void>
  setUser: (user: User) => void
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUserState] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let active = true
    api.restoreSession()
      .then((session) => { if (active) setUserState(session.user) })
      .catch(() => { setAccessToken(null); if (active) setUserState(null) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [])

  const value = useMemo<AuthContextValue>(() => ({
    user,
    loading,
    login: async (email, password) => { const session = await api.login({ email, password }); setUserState(session.user) },
    googleLogin: async (credential) => { const session = await api.googleLogin(credential); setUserState(session.user) },
    register: async (displayName, email, password) => { await api.register({ display_name: displayName, email, password }); const session = await api.login({ email, password }); setUserState(session.user) },
    logout: async () => { try { await api.logout() } finally { setUserState(null); setAccessToken(null) } },
    setUser: setUserState,
  }), [user, loading])

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const value = useContext(AuthContext)
  if (!value) throw new Error('useAuth must be used within AuthProvider.')
  return value
}

export function ProtectedRoute({ children }: { children: ReactNode }) {
  const { user, loading } = useAuth()
  const location = useLocation()
  if (loading) return <div className="full-screen-status"><span className="loading-spinner" /><p>Restoring your session…</p></div>
  if (!user) return <Navigate to={`/login?next=${encodeURIComponent(location.pathname + location.search)}`} replace />
  return children
}
