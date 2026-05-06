import { useEffect, useRef, useState } from 'react'
import { flushSync } from 'react-dom'
import { getMe, loginUser, registerUser, setAuthToken, updateMe } from '../utils/api'
import { clearStoredToken, getStoredToken, persistToken } from '../utils/authStorage'
import { onUnauthorized } from '../utils/authEvents'
import { AuthContext } from './AuthContextValue'

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => getStoredToken())
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)
  const authRequestId = useRef(0)
  const skipProfileHydrationRef = useRef(false)

  function invalidateAuthRequests() {
    authRequestId.current += 1
  }

  useEffect(() => {
    return onUnauthorized(() => {
      invalidateAuthRequests()
      clearStoredToken()
      setAuthToken(null)
      setToken(null)
      setUser(null)
      setLoading(false)
    })
  }, [])

  useEffect(() => {
    const requestId = ++authRequestId.current
    setAuthToken(token)
    if (!token) {
      skipProfileHydrationRef.current = false
      setUser(null)
      setLoading(false)
      return
    }
    if (skipProfileHydrationRef.current) {
      skipProfileHydrationRef.current = false
      setLoading(false)
      return
    }
    setLoading(true)
    getMe()
      .then((profile) => {
        if (authRequestId.current !== requestId) return
        setUser(profile)
      })
      .catch(() => {
        if (authRequestId.current !== requestId) return
        clearStoredToken()
        setToken(null)
        setUser(null)
        setAuthToken(null)
      })
      .finally(() => {
        if (authRequestId.current !== requestId) return
        setLoading(false)
      })
  }, [token])

  async function login(email, password) {
    const data = await loginUser({ email, password })
    invalidateAuthRequests()
    skipProfileHydrationRef.current = true
    persistToken(data.access_token)
    flushSync(() => {
      setAuthToken(data.access_token)
      setToken(data.access_token)
      setUser(data.user)
      setLoading(false)
    })
    return data
  }

  async function register(payload) {
    const data = await registerUser(payload)
    invalidateAuthRequests()
    skipProfileHydrationRef.current = true
    persistToken(data.access_token)
    flushSync(() => {
      setAuthToken(data.access_token)
      setToken(data.access_token)
      setUser(data.user)
      setLoading(false)
    })
    return data
  }

  async function refreshUser() {
    const profile = await getMe()
    setUser(profile)
    return profile
  }

  async function saveProfile(payload) {
    const profile = await updateMe(payload, token)
    setUser(profile)
    return profile
  }

  function logout() {
    invalidateAuthRequests()
    skipProfileHydrationRef.current = false
    clearStoredToken()
    setAuthToken(null)
    setToken(null)
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{ token, user, loading, login, register, refreshUser, saveProfile, logout }}>
      {children}
    </AuthContext.Provider>
  )
}
