import { useCallback, useEffect, useRef, useState } from 'react'
import { Bot, History, Mic, MicOff, Sparkles, Trash2, Volume2 } from 'lucide-react'
import { Badge, Button, Card, EmptyState, Input, SectionTitle, Select } from '../components/ui'
import { useAuth } from '../context/useAuth'
import { fetchAssistantSuggestions, sendAssistantMessage } from '../utils/api'
import { clearAssistantHistory, loadAssistantHistory, saveAssistantHistory } from '../utils/assistantHistoryStorage'
import {
  canUseSpeechRecognition,
  canUseSpeechSynthesis,
  createSpeechRecognizer,
  speakText,
  stopSpeaking,
} from '../utils/speech'

function formatApiDetail(detail) {
  if (detail == null) return 'Request failed'
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail.map((item) => (typeof item === 'object' && item?.msg ? item.msg : JSON.stringify(item))).join(' · ')
  }
  return 'Request failed'
}

function RichAnswer({ text }) {
  if (!text) return null
  const parts = text.split(/(\*\*.+?\*\*)/g)
  return (
    <>
      {parts.map((chunk, i) => {
        const m = chunk.match(/^\*\*(.+)\*\*$/)
        if (m) return <strong key={i} className="font-semibold text-slate-950">{m[1]}</strong>
        return <span key={i}>{chunk}</span>
      })}
    </>
  )
}

const WELCOME = {
  role: 'assistant',
  content:
    "Hi — I'm the **StaySense** pricing copilot. I answer using **your latest prediction**, your **saved listings** when you're signed in, and the same **market engine** as Host studio and Investor lab. Use the **microphone** to dictate, **play** on a reply to hear it, and your thread is **saved in this browser**.",
  insights: [],
  welcome: true,
}

const MAX_STORED_MESSAGES = 80

function normalizeStoredMessages(raw) {
  if (!Array.isArray(raw)) return null
  const out = []
  for (const item of raw) {
    if (item && typeof item === 'object' && (item.role === 'user' || item.role === 'assistant') && typeof item.content === 'string') {
      out.push({
        role: item.role,
        content: item.content,
        insights: Array.isArray(item.insights) ? item.insights : undefined,
        sources: Array.isArray(item.sources) ? item.sources : undefined,
        intent: typeof item.intent === 'string' ? item.intent : undefined,
        generator: item.generator === 'llm' || item.generator === 'rules' || item.generator === 'policy' ? item.generator : undefined,
        chatRole: typeof item.chatRole === 'string' ? item.chatRole : (typeof item.chat_role === 'string' ? item.chat_role : undefined),
        welcome: item.welcome === true,
      })
    }
  }
  return out.length ? out : null
}

export default function AssistantPage() {
  const { token, user } = useAuth()
  const userId = user?.id ?? 'anon'
  const [message, setMessage] = useState('')
  const [sessionId, setSessionId] = useState(null)
  const [messages, setMessages] = useState([WELCOME])
  const [suggestions, setSuggestions] = useState([])
  const [activeRole, setActiveRole] = useState('guest')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [voiceLang, setVoiceLang] = useState(() => {
    try {
      const nav = typeof navigator !== 'undefined' ? navigator.language || 'fr-FR' : 'fr-FR'
      if (nav.startsWith('fr')) return 'fr-FR'
      if (nav.startsWith('ar')) return 'ar-TN'
      return 'en-US'
    } catch {
      return 'fr-FR'
    }
  })
  const [listening, setListening] = useState(false)
  const [speechInterim, setSpeechInterim] = useState('')
  const [autoRead, setAutoRead] = useState(false)
  const [ttsMessageIndex, setTtsMessageIndex] = useState(null)
  const scrollAnchorRef = useRef(null)
  const recognizerRef = useRef(null)
  const saveTimerRef = useRef(null)

  useEffect(() => {
    fetchAssistantSuggestions()
      .then((data) => {
        setSuggestions(Array.isArray(data) ? data : (data?.prompts_for_you || []))
        setActiveRole(data?.active_role || 'guest')
      })
      .catch(() => {})
  }, [])

  /** Hydrate history from localStorage when the signed-in user changes */
  useEffect(() => {
    try {
      window.speechSynthesis?.cancel()
    } catch {
      /* ignore */
    }
    recognizerRef.current?.abort()
    recognizerRef.current = null
    setListening(false)
    setSpeechInterim('')
    setTtsMessageIndex(null)
    const stored = loadAssistantHistory(userId)
    const normalized = stored?.messages ? normalizeStoredMessages(stored.messages) : null
    if (normalized?.length) {
      setMessages(normalized)
      setSessionId(stored.sessionId ?? null)
    } else {
      setMessages([WELCOME])
      setSessionId(null)
    }
  }, [userId])

  /** Persist history (debounced) */
  useEffect(() => {
    if (saveTimerRef.current) clearTimeout(saveTimerRef.current)
    saveTimerRef.current = setTimeout(() => {
      const trimmed = messages.slice(-MAX_STORED_MESSAGES)
      saveAssistantHistory(userId, { sessionId, messages: trimmed })
    }, 400)
    return () => {
      if (saveTimerRef.current) clearTimeout(saveTimerRef.current)
    }
  }, [messages, sessionId, userId])

  useEffect(() => {
    scrollAnchorRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [messages, loading])

  useEffect(() => () => {
    recognizerRef.current?.abort()
    stopSpeaking()
  }, [])

  const stopListening = useCallback(() => {
    recognizerRef.current?.abort()
    recognizerRef.current = null
    setListening(false)
    setSpeechInterim('')
  }, [])

  const startListening = useCallback(() => {
    if (!canUseSpeechRecognition()) {
      setError('Voice input is not supported in this browser. Try Chrome or Edge.')
      return
    }
    setError('')
    stopSpeaking()
    const rec = createSpeechRecognizer({
      lang: voiceLang,
      onInterim: (t) => setSpeechInterim(t),
      onFinal: (t) => {
        if (!t) return
        setMessage((prev) => {
          const base = prev.trim()
          return base ? `${base} ${t}` : t
        })
        setSpeechInterim('')
      },
      onError: (e) => {
        const msg = e?.error === 'not-allowed' ? 'Microphone access denied.' : `Voice input error: ${e?.error || 'unknown'}`
        setError(msg)
        stopListening()
      },
    })
    if (!rec) {
      setError('Could not start voice recognition.')
      return
    }
    recognizerRef.current = rec
    setListening(true)
    setSpeechInterim('')
    rec.start()
  }, [voiceLang, stopListening])

  const toggleListening = useCallback(() => {
    if (listening) {
      recognizerRef.current?.stop()
      stopListening()
    } else {
      startListening()
    }
  }, [listening, startListening, stopListening])

  const clearConversation = useCallback(() => {
    stopListening()
    stopSpeaking()
    clearAssistantHistory(userId)
    setSessionId(null)
    setMessages([WELCOME])
  }, [userId, stopListening])

  const playMessageAloud = useCallback(
    (text, index) => {
      if (!canUseSpeechSynthesis()) {
        setError('Text-to-speech is not supported in this browser.')
        return
      }
      setError('')
      stopSpeaking()
      setTtsMessageIndex(index)
      speakText(`${text}`, {
        lang: voiceLang,
        onEnd: () => setTtsMessageIndex(null),
        onError: () => setTtsMessageIndex(null),
      })
    },
    [voiceLang]
  )

  async function handleSend(nextMessage = message) {
    if (!nextMessage.trim()) return
    stopListening()
    stopSpeaking()
    setTtsMessageIndex(null)
    setLoading(true)
    setError('')
    const userMessage = { role: 'user', content: nextMessage }
    setMessage('')
    try {
      const response = await sendAssistantMessage({ message: nextMessage, session_id: sessionId, language: voiceLang }, token)
      setSessionId(response.session_id)
      if (response.role) setActiveRole(response.role)
      const assistantMsg = {
        role: 'assistant',
        content: response.answer,
        insights: response.insights,
        sources: response.sources,
        intent: response.intent,
        generator: response.generator,
        chatRole: response.role,
      }
      setMessages((current) => {
        const next = [...current, userMessage, assistantMsg]
        if (autoRead && canUseSpeechSynthesis()) {
          const idx = next.length - 1
          queueMicrotask(() => {
            setTtsMessageIndex(idx)
            speakText(response.answer, {
              lang: voiceLang,
              onEnd: () => setTtsMessageIndex(null),
              onError: () => setTtsMessageIndex(null),
            })
          })
        }
        return next
      })
    } catch (err) {
      setMessages((current) => [...current, userMessage])
      setError(formatApiDetail(err?.response?.data?.detail) || 'The assistant is unavailable right now.')
    } finally {
      setLoading(false)
    }
  }

  const sttSupported = canUseSpeechRecognition()
  const ttsSupported = canUseSpeechSynthesis()

  return (
    <div className="space-y-6 page-enter">
      <SectionTitle
        eyebrow="AI assistant"
        title="Ask the platform to reason through pricing decisions"
        description="Project-scoped chat for English, French, and Arabic/Tunisian questions. It uses Claude when configured, otherwise a local rules engine; role boundaries are enforced either way."
        actions={(
          <div className="flex flex-wrap items-center gap-2">
            <label className="flex items-center gap-2 rounded-2xl border border-slate-200 bg-white px-3 py-2 text-xs text-slate-600">
              <input
                type="checkbox"
                checked={autoRead}
                onChange={(e) => setAutoRead(e.target.checked)}
                className="rounded border-slate-300"
              />
              Auto-read replies
            </label>
            <Button type="button" tone="secondary" onClick={clearConversation} className="!py-2 !text-xs">
              <Trash2 className="mr-1.5 inline h-3.5 w-3.5" />
              Clear history
            </Button>
          </div>
        )}
      />

      {error ? <EmptyState title="Assistant unavailable" description={error} /> : null}

      <div className="grid gap-6 xl:grid-cols-[0.72fr,1.28fr]">
        <Card>
          <p className="text-sm font-semibold text-slate-900">Suggested prompts</p>
          <p className="mt-1 text-xs text-slate-500">Starters for your current role: {activeRole}. Your own wording drives the reply, including French and Arabic/Tunisian dialect.</p>
          <div className="mt-4 space-y-3">
            {suggestions.map((item) => (
              <button
                type="button"
                key={item.question}
                onClick={() => handleSend(item.question)}
                className="w-full rounded-2xl border border-slate-200 p-4 text-left text-sm text-slate-600 transition hover:border-cyan-500 hover:bg-cyan-50"
              >
                <span className="font-semibold text-slate-900">{item.category}</span>
                <p className="mt-2">{item.question}</p>
              </button>
            ))}
          </div>
        </Card>

        <Card className="flex min-h-[640px] flex-col">
          <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-200 pb-4">
            <div className="flex items-center gap-3">
              <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-cyan-500/10">
                <Bot className="h-5 w-5 text-cyan-700" />
              </div>
              <div>
                <p className="font-semibold text-slate-900">StaySense assistant</p>
                <p className="text-sm text-slate-500">Project-only answers with {activeRole} role scope</p>
              </div>
            </div>
            <div className="flex flex-wrap items-end gap-2 md:max-w-[280px]">
              <Select
                label="Voice language"
                value={voiceLang}
                onChange={(e) => setVoiceLang(e.target.value)}
                className="min-w-[140px]"
              >
                <option value="fr-FR">Français (FR)</option>
                <option value="en-US">English (US)</option>
                <option value="ar-TN">Arabic / Tunisian</option>
                <option value="ar-SA">Arabic</option>
              </Select>
            </div>
          </div>

          <div className="mt-2 flex flex-wrap gap-2 text-[11px] text-slate-500">
            <span className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2 py-1">
              <History className="h-3 w-3" />
              {sttSupported ? 'Mic: supported' : 'Mic: not available'}
            </span>
            <span className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2 py-1">
              <Volume2 className="h-3 w-3" />
              {ttsSupported ? 'Read aloud: supported' : 'TTS: not available'}
            </span>
          </div>

          <div className="mt-5 flex-1 space-y-4 overflow-y-auto pr-2">
            {messages.map((item, index) => (
              <div
                key={`${item.role}-${index}-${item.welcome ? 'w' : ''}-${item.content?.slice(0, 12)}`}
                className={`max-w-[90%] rounded-3xl p-4 ${item.role === 'user' ? 'ml-auto bg-slate-950 text-white' : 'bg-cyan-50 text-slate-900'}`}
              >
                {item.role === 'assistant' && (item.intent || item.generator) && !item.welcome ? (
                  <div className="mb-2 flex flex-wrap items-center gap-2">
                    {item.generator === 'llm' ? (
                      <Badge tone="accent">
                        <span className="text-[10px] uppercase tracking-wide">Claude</span>
                      </Badge>
                    ) : item.generator === 'policy' ? (
                      <Badge tone="neutral">
                        <span className="text-[10px] uppercase tracking-wide">Role scope</span>
                      </Badge>
                    ) : null}
                    {item.intent && item.intent !== 'llm' && item.intent !== 'default' ? (
                      <Badge tone="neutral">
                        <span className="text-[10px] uppercase tracking-wide">{item.intent.replace(/_/g, ' ')}</span>
                      </Badge>
                    ) : item.generator === 'rules' ? (
                      <Badge tone="neutral">
                        <span className="text-[10px] uppercase tracking-wide">Rules engine</span>
                      </Badge>
                    ) : null}
                    {item.sources?.length ? (
                      <span className="flex flex-wrap items-center gap-1 text-[10px] font-medium uppercase tracking-wide text-slate-500">
                        <Sparkles className="h-3 w-3" />
                        {item.sources.map((s) => (
                          <span key={`${s.type}-${s.id ?? s.city}`} className="rounded-full bg-white/80 px-2 py-0.5">
                            {s.type}
                            {s.city ? ` · ${s.city}` : ''}
                            {s.id != null ? ` #${s.id}` : ''}
                          </span>
                        ))}
                      </span>
                    ) : null}
                  </div>
                ) : null}
                <div className={`flex gap-2 ${item.role === 'user' ? 'flex-row-reverse' : 'flex-row'}`}>
                  <div className="min-w-0 flex-1">
                    <p className={`text-sm leading-6 ${item.role === 'assistant' ? 'whitespace-pre-wrap' : ''}`}>
                      <RichAnswer text={item.content} />
                    </p>
                    {item.insights?.length ? (
                      <div className="mt-4 space-y-2 border-t border-slate-200/70 pt-3">
                        {item.insights.map((insight) => (
                          <p key={insight} className="text-xs text-slate-600">{insight}</p>
                        ))}
                      </div>
                    ) : null}
                  </div>
                  {ttsSupported ? (
                    <button
                      type="button"
                      title={item.role === 'user' ? 'Read your message aloud' : 'Read reply aloud'}
                      aria-label={item.role === 'user' ? 'Read your message aloud' : 'Read this reply aloud'}
                      onClick={() => playMessageAloud(item.content, index)}
                      className={`mt-0.5 shrink-0 self-start rounded-xl border p-2 transition ${ttsMessageIndex === index ? 'border-cyan-600 bg-cyan-100 text-cyan-900' : item.role === 'user' ? 'border-slate-600 bg-slate-800 text-slate-100 hover:border-slate-500' : 'border-slate-200 bg-white text-slate-600 hover:border-cyan-400'}`}
                    >
                      <Volume2 className="h-4 w-4" />
                    </button>
                  ) : null}
                </div>
              </div>
            ))}
            {loading ? (
              <div className="max-w-[90%] rounded-3xl border border-dashed border-cyan-300 bg-cyan-50/50 p-4 text-sm text-slate-600">
                Thinking with your workspace context…
              </div>
            ) : null}
            <div ref={scrollAnchorRef} />
          </div>

          <form
            className="mt-5 flex flex-col gap-3 border-t border-slate-200 pt-4 md:flex-row md:items-end"
            onSubmit={(event) => {
              event.preventDefault()
              handleSend()
            }}
          >
            <div className="flex flex-1 flex-col gap-2">
              <Input
                label="Message"
                value={message}
                onChange={(event) => setMessage(event.target.value)}
                placeholder={listening ? 'Listening… speak now' : 'Type or use the microphone…'}
                className="flex-1"
              />
              {speechInterim ? (
                <p className="text-xs italic text-slate-500">Live: {speechInterim}</p>
              ) : null}
            </div>
            <div className="flex items-end gap-2">
              <button
                type="button"
                title={listening ? 'Stop recording' : 'Speak to type'}
                aria-pressed={listening}
                aria-label={listening ? 'Stop voice input' : 'Start voice input'}
                onClick={toggleListening}
                disabled={!sttSupported || loading}
                className={`rounded-2xl border px-4 py-3 text-sm font-semibold transition ${listening ? 'border-rose-300 bg-rose-50 text-rose-700' : 'border-slate-200 bg-white text-slate-800 hover:border-slate-300'} disabled:cursor-not-allowed disabled:opacity-40`}
              >
                {listening ? <MicOff className="h-5 w-5" /> : <Mic className="h-5 w-5" />}
              </button>
              <Button tone="accent" type="submit" disabled={loading}>{loading ? 'Thinking...' : 'Send'}</Button>
            </div>
          </form>
        </Card>
      </div>
    </div>
  )
}
