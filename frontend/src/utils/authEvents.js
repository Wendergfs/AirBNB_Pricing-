const UNAUTHORIZED_EVENT = 'staysense:unauthorized'
const AUTH_REASON_KEY = 'staysense_auth_reason'
const SESSION_EXPIRED = 'session_expired'

export function emitUnauthorized(reason = SESSION_EXPIRED) {
  if (typeof window === 'undefined') return
  window.sessionStorage.setItem(AUTH_REASON_KEY, reason)
  window.dispatchEvent(new CustomEvent(UNAUTHORIZED_EVENT, { detail: { reason } }))
}

export function consumeAuthReason() {
  if (typeof window === 'undefined') return null
  const reason = window.sessionStorage.getItem(AUTH_REASON_KEY)
  if (reason) {
    window.sessionStorage.removeItem(AUTH_REASON_KEY)
  }
  return reason
}

export function onUnauthorized(handler) {
  if (typeof window === 'undefined') return () => {}
  const listener = (event) => handler(event.detail?.reason || SESSION_EXPIRED)
  window.addEventListener(UNAUTHORIZED_EVENT, listener)
  return () => window.removeEventListener(UNAUTHORIZED_EVENT, listener)
}

export function isSessionExpiredReason(reason) {
  return reason === SESSION_EXPIRED
}
