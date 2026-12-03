import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { api } from '../lib/api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [admin, setAdmin] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem('smartshop_admin') || 'null')
    } catch {
      return null
    }
  })
  const [loading, setLoading] = useState(!!localStorage.getItem('smartshop_token'))

  useEffect(() => {
    if (!localStorage.getItem('smartshop_token')) {
      setLoading(false)
      return
    }
    api.get('/api/auth/me')
      .then((me) => {
        setAdmin(me)
        localStorage.setItem('smartshop_admin', JSON.stringify(me))
      })
      .catch(() => {
        localStorage.removeItem('smartshop_token')
        setAdmin(null)
      })
      .finally(() => setLoading(false))
  }, [])

  const login = useCallback(async (email, password) => {
    const data = await api.post('/api/auth/login', { email, password })
    localStorage.setItem('smartshop_token', data.access_token)
    localStorage.setItem('smartshop_admin', JSON.stringify(data.admin))
    setAdmin(data.admin)
    return data.admin
  }, [])

  const logout = useCallback(() => {
    localStorage.removeItem('smartshop_token')
    localStorage.removeItem('smartshop_admin')
    setAdmin(null)
  }, [])

  const value = useMemo(() => ({ admin, loading, login, logout }), [admin, loading, login, logout])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  return useContext(AuthContext)
}
