import axios from 'axios'
import { clearStoredToken, getStoredToken } from './authStorage'
import { emitUnauthorized } from './authEvents'

const API_PREFIX = import.meta.env.DEV
  ? '/api/v1'
  : (import.meta.env.VITE_API_BASE_URL || '/api/v1')

const api = axios.create({
  baseURL: API_PREFIX,
  timeout: 20000,
  headers: { 'Content-Type': 'application/json' },
})

const AUTH_EXEMPT_PATHS = ['/auth/login', '/auth/register']

function logProtectedRequest(method, path, explicitToken, resolvedToken) {
  if (!import.meta.env.DEV) return
  console.debug('[auth-request]', {
    method,
    path,
    origin: window.location.origin,
    baseURL: api.defaults.baseURL,
    hasExplicitToken: Boolean(explicitToken),
    hasResolvedToken: Boolean(resolvedToken),
  })
}

function getAuthConfig(config = {}, explicitToken) {
  const token = explicitToken || getStoredToken()
  logProtectedRequest(config.method || 'GET', config.url || 'unknown', explicitToken, token)
  if (!token) return config
  return {
    ...config,
    headers: {
      ...(config.headers || {}),
      Authorization: `Bearer ${token}`,
    },
  }
}

api.interceptors.request.use((config) => {
  const token = getStoredToken()
  const hasAuthHeader = Boolean(config.headers?.Authorization)

  if (token && !hasAuthHeader) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error?.response?.status
    const requestPath = error?.config?.url || ''
    const isAuthExempt = AUTH_EXEMPT_PATHS.some((path) => requestPath.includes(path))

    if (status === 401 && !isAuthExempt) {
      clearStoredToken()
      delete api.defaults.headers.common.Authorization
      emitUnauthorized()
    }

    return Promise.reject(error)
  }
)

export function setAuthToken(token) {
  if (token) {
    api.defaults.headers.common.Authorization = `Bearer ${token}`
  } else {
    delete api.defaults.headers.common.Authorization
  }
}

export async function loginUser(payload) {
  const { data } = await api.post('/auth/login', payload)
  return data
}

export async function registerUser(payload) {
  const { data } = await api.post('/auth/register', payload)
  return data
}

export async function getMe() {
  const { data } = await api.get('/auth/me', getAuthConfig({ method: 'GET', url: '/auth/me' }))
  return data
}

export async function updateMe(payload, token) {
  const { data } = await api.patch('/auth/me', payload, getAuthConfig({ method: 'PATCH', url: '/auth/me' }, token))
  return data
}

export async function fetchMyNotifications(token, limit = 12) {
  const { data } = await api.get(
    '/auth/notifications',
    getAuthConfig({ method: 'GET', url: '/auth/notifications', params: { limit } }, token)
  )
  return data
}

export async function markNotificationRead(id, token) {
  const { data } = await api.patch(
    `/auth/notifications/${id}/read`,
    {},
    getAuthConfig({ method: 'PATCH', url: `/auth/notifications/${id}/read` }, token)
  )
  return data
}

export async function markAllNotificationsRead(token) {
  const { data } = await api.post(
    '/auth/notifications/read-all',
    {},
    getAuthConfig({ method: 'POST', url: '/auth/notifications/read-all' }, token)
  )
  return data
}

export async function fetchReferenceData() {
  const { data } = await api.get('/pricing/reference-data')
  return data
}

export async function fetchCities(country) {
  const { data } = await api.get('/cities', { params: country ? { country } : {} })
  return data
}

export async function fetchZones(city, country) {
  const { data } = await api.get('/zones', { params: { ...(city ? { city } : {}), ...(country ? { country } : {}) } })
  return data
}

export async function fetchPropertyTypes() {
  const { data } = await api.get('/property-types')
  return data
}

export async function predictPrice(payload) {
  const { data } = await api.post('/pricing/predict', payload)
  return data
}

export async function simulatePricing(payload) {
  const { data } = await api.post('/pricing/simulate', payload)
  return data
}

export async function fetchDashboard(city, country) {
  const { data } = await api.get('/analytics/dashboard', { params: { ...(city ? { city } : {}), ...(country ? { country } : {}) } })
  return data
}

export async function fetchMarketMap(city, country) {
  const { data } = await api.get('/analytics/market-map', { params: { ...(city ? { city } : {}), ...(country ? { country } : {}) } })
  return data
}

export async function fetchZoneComparison(city, country) {
  const { data } = await api.get('/analytics/zone-comparison', { params: { city, ...(country ? { country } : {}) } })
  return data
}

export async function fetchPredictionHistory(token) {
  const { data } = await api.get('/analytics/history', getAuthConfig({ method: 'GET', url: '/analytics/history' }, token))
  return data
}

export async function fetchProperties(city, token) {
  const { data } = await api.get(
    '/properties/',
    getAuthConfig({ method: 'GET', url: '/properties/', params: city ? { city } : {} }, token)
  )
  return data
}

export async function createProperty(payload, token) {
  const { data } = await api.post('/properties/', payload, getAuthConfig({ method: 'POST', url: '/properties/' }, token))
  return data
}

export async function createDemoProperties(token) {
  const { data } = await api.post('/properties/demo', {}, getAuthConfig({ method: 'POST', url: '/properties/demo' }, token))
  return data
}

export async function updateProperty(id, payload, token) {
  const { data } = await api.patch(
    `/properties/${id}`,
    payload,
    getAuthConfig({ method: 'PATCH', url: `/properties/${id}` }, token)
  )
  return data
}

export async function deleteProperty(id, token) {
  const { data } = await api.delete(`/properties/${id}`, getAuthConfig({ method: 'DELETE', url: `/properties/${id}` }, token))
  return data
}

export async function fetchAssistantSuggestions() {
  const { data } = await api.get('/assistant/suggestions')
  return data
}

export async function sendAssistantMessage(payload, token) {
  const { data } = await api.post(
    '/assistant/chat',
    payload,
    getAuthConfig({ method: 'POST', url: '/assistant/chat' }, token)
  )
  return data
}

export async function fetchAdminOverview(token) {
  const { data } = await api.get('/admin/overview', getAuthConfig({ method: 'GET', url: '/admin/overview' }, token))
  return data
}

export async function fetchAdminUsers(token) {
  const { data } = await api.get('/admin/users', getAuthConfig({ method: 'GET', url: '/admin/users' }, token))
  return data
}

export async function updateAdminUser(id, payload, token) {
  const { data } = await api.patch(
    `/admin/users/${id}`,
    payload,
    getAuthConfig({ method: 'PATCH', url: `/admin/users/${id}` }, token)
  )
  return data
}

export async function fetchSystemState(token) {
  const { data } = await api.get('/admin/system', getAuthConfig({ method: 'GET', url: '/admin/system' }, token))
  return data
}

export default api
