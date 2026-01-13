import { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { clearSession, getCurrentUser, loginRequest, logoutRequest, onSessionExpired, refreshSession } from '../lib/api'
import type { User } from '../lib/api'

type AuthState = {
  user: User | null
  loading: boolean
  login: (email: string, password: string) => Promise<void>
  logout: () => Promise<void>
}
const AuthContext = createContext<AuthState | null>(null)
export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)
  const revision = useRef(0)
  useEffect(() => {
    let active = true
    const currentRevision = revision.current
    const unsubscribe = onSessionExpired(() => { if (active) setUser(null) })
    void (async () => {
      try {
        if (await refreshSession()) {
          const current = await getCurrentUser()
          if (active && currentRevision === revision.current) setUser(current)
        }
      } catch {
        if (active && currentRevision === revision.current) { clearSession(); setUser(null) }
      } finally {
        if (active) setLoading(false)
      }
    })()
    return () => { active = false; unsubscribe() }
  }, [])
  const login = useCallback(async (email: string, password: string) => {
    const currentRevision = ++revision.current
    await loginRequest(email, password)
    try {
      const current = await getCurrentUser()
      if (currentRevision === revision.current) setUser(current)
    } catch (error) {
      if (currentRevision === revision.current) clearSession()
      throw error
    }
  }, [])
  const logout = useCallback(async () => {
    revision.current++
    setUser(null)
    await logoutRequest()
  }, [])
  return <AuthContext.Provider value={{ user, loading, login, logout }}>{children}</AuthContext.Provider>
}
export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth requires AuthProvider')
  return context
}