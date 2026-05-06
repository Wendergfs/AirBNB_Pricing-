/**
 * Web Speech API helpers (Chrome / Edge / Safari with webkit prefix).
 * STT: SpeechRecognition · TTS: speechSynthesis
 */

export function canUseSpeechRecognition() {
  return typeof window !== 'undefined' && !!(window.SpeechRecognition || window.webkitSpeechRecognition)
}

export function canUseSpeechSynthesis() {
  return typeof window !== 'undefined' && !!window.speechSynthesis
}

/** Flatten **markdown** bold markers for TTS */
export function stripForSpeech(text) {
  if (!text) return ''
  return text
    .replace(/\*\*(.+?)\*\*/g, '$1')
    .replace(/\s+/g, ' ')
    .trim()
}

let currentUtterance = null

export function stopSpeaking() {
  try {
    window.speechSynthesis?.cancel()
  } catch {
    /* ignore */
  }
  currentUtterance = null
}

/**
 * @param {string} text
 * @param {{ lang?: string; rate?: number; onEnd?: () => void; onError?: (e: Event) => void }} [opts]
 */
export function speakText(text, opts = {}) {
  if (!canUseSpeechSynthesis()) {
    opts.onError?.(new Error('Speech synthesis not supported'))
    return null
  }
  stopSpeaking()
  const plain = stripForSpeech(text)
  if (!plain) {
    opts.onEnd?.()
    return null
  }
  const u = new SpeechSynthesisUtterance(plain)
  u.lang = opts.lang || 'fr-FR'
  u.rate = typeof opts.rate === 'number' ? opts.rate : 1
  u.pitch = typeof opts.pitch === 'number' ? opts.pitch : 1
  u.onend = () => {
    currentUtterance = null
    opts.onEnd?.()
  }
  u.onerror = (e) => {
    currentUtterance = null
    opts.onError?.(e)
  }
  currentUtterance = u
  window.speechSynthesis.speak(u)
  return u
}

/**
 * @param {{ lang?: string; onInterim?: (t: string) => void; onFinal?: (t: string) => void; onError?: (e: Event) => void }} opts
 * @returns {{ start: () => void; stop: () => void; abort: () => void } | null}
 */
export function createSpeechRecognizer(opts = {}) {
  const SR = typeof window !== 'undefined' && (window.SpeechRecognition || window.webkitSpeechRecognition)
  if (!SR) return null

  const recognition = new SR()
  recognition.lang = opts.lang || 'fr-FR'
  recognition.interimResults = true
  recognition.continuous = true

  recognition.onresult = (event) => {
    let interim = ''
    let final = ''
    for (let i = event.resultIndex; i < event.results.length; i += 1) {
      const res = event.results[i]
      const chunk = res[0]?.transcript ?? ''
      if (res.isFinal) final += chunk
      else interim += chunk
    }
    if (interim && opts.onInterim) opts.onInterim(interim)
    if (final && opts.onFinal) opts.onFinal(final.trim())
  }

  recognition.onerror = (e) => {
    opts.onError?.(e)
  }

  return {
    start() {
      try {
        recognition.start()
      } catch {
        /* already started */
      }
    },
    stop() {
      try {
        recognition.stop()
      } catch {
        /* ignore */
      }
    },
    abort() {
      try {
        recognition.abort()
      } catch {
        /* ignore */
      }
    },
  }
}
