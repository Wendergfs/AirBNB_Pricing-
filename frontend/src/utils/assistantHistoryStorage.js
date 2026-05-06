const VERSION = 1
const prefix = 'staysense:assistant'

export function assistantStorageKey(userId) {
  return `${prefix}:v${VERSION}:${userId ?? 'anon'}`
}

/**
 * @param {number|string|null|undefined} userId
 * @returns {{ sessionId: string|null, messages: unknown[] } | null}
 */
export function loadAssistantHistory(userId) {
  try {
    const raw = localStorage.getItem(assistantStorageKey(userId))
    if (!raw) return null
    const data = JSON.parse(raw)
    if (!data || typeof data !== 'object' || !Array.isArray(data.messages)) return null
    return {
      sessionId: typeof data.sessionId === 'string' ? data.sessionId : null,
      messages: data.messages,
    }
  } catch {
    return null
  }
}

/**
 * @param {number|string|null|undefined} userId
 * @param {{ sessionId: string|null, messages: unknown[] }} payload
 */
export function saveAssistantHistory(userId, payload) {
  try {
    const body = {
      v: VERSION,
      savedAt: Date.now(),
      sessionId: payload.sessionId,
      messages: payload.messages,
    }
    localStorage.setItem(assistantStorageKey(userId), JSON.stringify(body))
  } catch {
    /* quota or private mode */
  }
}

export function clearAssistantHistory(userId) {
  try {
    localStorage.removeItem(assistantStorageKey(userId))
  } catch {
    /* ignore */
  }
}
