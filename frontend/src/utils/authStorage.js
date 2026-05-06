const PRIMARY_TOKEN_KEY = 'staysense_token'
const LEGACY_TOKEN_KEY = 'token'

export function getStoredToken() {
  return localStorage.getItem(PRIMARY_TOKEN_KEY) || localStorage.getItem(LEGACY_TOKEN_KEY) || null
}

export function persistToken(token) {
  if (!token) {
    clearStoredToken()
    return
  }
  localStorage.setItem(PRIMARY_TOKEN_KEY, token)
  localStorage.setItem(LEGACY_TOKEN_KEY, token)
}

export function clearStoredToken() {
  localStorage.removeItem(PRIMARY_TOKEN_KEY)
  localStorage.removeItem(LEGACY_TOKEN_KEY)
}

export function tokenStorageKeys() {
  return { primary: PRIMARY_TOKEN_KEY, legacy: LEGACY_TOKEN_KEY }
}
