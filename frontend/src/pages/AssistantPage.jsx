import { useCallback, useEffect, useRef, useState } from 'react'
import { Bot, Brain, History, ImagePlus, Mic, MicOff, Send, Sparkles, Trash2, Volume2, X } from 'lucide-react'
import { useAuth } from '../context/useAuth'
import { fetchAssistantSuggestions, sendAssistantMessage } from '../utils/api'
import { clearAssistantHistory, loadAssistantHistory, saveAssistantHistory } from '../utils/assistantHistoryStorage'
import { canUseSpeechRecognition, canUseSpeechSynthesis, createSpeechRecognizer, speakText, stopSpeaking } from '../utils/speech'

function formatApiDetail(detail) {
  if (detail == null) return 'Request failed'
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) return detail.map((item) => (typeof item === 'object' && item?.msg ? item.msg : JSON.stringify(item))).join(' - ')
  return 'Request failed'
}

function RichAnswer({ text }) {
  if (!text) return null
  const parts = text.split(/(\*\*.+?\*\*)/g)
  return <>{parts.map((chunk, index) => { const match = chunk.match(/^\*\*(.+)\*\*$/); return match ? <strong key={index}>{match[1]}</strong> : <span key={index}>{chunk}</span> })}</>
}

const WELCOME = {
  role: 'assistant',
  content: "Welcome to **Staylytics AI Investor Assistant**. I can analyze Airbnb markets, compare cities, estimate ROI, explain risk, identify undervalued zones, and recommend pricing strategies using platform data. Ask me where you should invest next.",
  insights: [],
  welcome: true,
}

const DEFAULT_SUGGESTIONS = [
  { category: 'Market Analysis', question: 'Analyze the Barcelona Airbnb market: ROI, risks, and growth potential.' },
  { category: 'City Comparison', question: 'Compare Lisbon vs Madrid for a short-term rental investor.' },
  { category: 'ROI Strategy', question: 'What is the safest European market for long-term Airbnb growth?' },
  { category: 'Risk', question: 'What are the biggest risks in the London Airbnb market?' },
  { category: 'Pricing', question: 'How should I price a two-bedroom Airbnb in Paris for high occupancy?' },
  { category: 'Opportunity', question: 'Which markets look undervalued right now?' },
]

function normalizeStoredMessages(raw) {
  if (!Array.isArray(raw)) return null
  const out = []
  for (const item of raw) {
    if (item && typeof item === 'object' && (item.role === 'user' || item.role === 'assistant') && typeof item.content === 'string') {
      out.push({ role: item.role, content: item.content, insights: Array.isArray(item.insights) ? item.insights : undefined, sources: Array.isArray(item.sources) ? item.sources : undefined, intent: typeof item.intent === 'string' ? item.intent : undefined, generator: item.generator, welcome: item.welcome === true })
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
  const [suggestions, setSuggestions] = useState(DEFAULT_SUGGESTIONS)
  const [activeRole, setActiveRole] = useState('investor')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [voiceLang, setVoiceLang] = useState(() => {
    try {
      const lang = typeof navigator !== 'undefined' ? navigator.language || 'en-US' : 'en-US'
      if (lang.startsWith('fr')) return 'fr-FR'
      if (lang.startsWith('ar')) return 'ar-TN'
      return 'en-US'
    } catch {
      return 'en-US'
    }
  })
  const [listening, setListening] = useState(false)
  const [speechInterim, setSpeechInterim] = useState('')
  const [autoRead, setAutoRead] = useState(false)
  const [ttsIdx, setTtsIdx] = useState(null)
  const [attachedImage, setAttachedImage] = useState(null)
  const scrollRef = useRef(null)
  const recognizerRef = useRef(null)
  const saveTimer = useRef(null)
  const inputRef = useRef(null)

  useEffect(() => {
    fetchAssistantSuggestions()
      .then((payload) => {
        const next = Array.isArray(payload) ? payload : (payload?.prompts_for_you || [])
        setSuggestions(next.length ? next : DEFAULT_SUGGESTIONS)
        setActiveRole(payload?.active_role || 'investor')
      })
      .catch(() => setSuggestions(DEFAULT_SUGGESTIONS))
  }, [])

  useEffect(() => {
    try { window.speechSynthesis?.cancel() } catch {}
    recognizerRef.current?.abort()
    recognizerRef.current = null
    setListening(false)
    setSpeechInterim('')
    setTtsIdx(null)
    const stored = loadAssistantHistory(userId)
    const norm = stored?.messages ? normalizeStoredMessages(stored.messages) : null
    if (norm?.length) {
      setMessages(norm)
      setSessionId(stored.sessionId ?? null)
    } else {
      setMessages([WELCOME])
      setSessionId(null)
    }
  }, [userId])

  useEffect(() => {
    if (saveTimer.current) clearTimeout(saveTimer.current)
    saveTimer.current = setTimeout(() => saveAssistantHistory(userId, { sessionId, messages: messages.slice(-80) }), 400)
    return () => { if (saveTimer.current) clearTimeout(saveTimer.current) }
  }, [messages, sessionId, userId])

  useEffect(() => { scrollRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' }) }, [messages, loading])
  useEffect(() => () => { recognizerRef.current?.abort(); stopSpeaking() }, [])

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
      onInterim: (text) => setSpeechInterim(text),
      onFinal: (text) => {
        if (!text) return
        setMessage((previous) => {
          const base = previous.trim()
          return base ? `${base} ${text}` : text
        })
        setSpeechInterim('')
      },
      onError: (event) => {
        setError(event?.error === 'not-allowed' ? 'Microphone permission was denied.' : `Voice recognition error: ${event?.error || 'unknown'}`)
        stopListening()
      },
    })
    if (!rec) {
      setError('Unable to start voice recognition.')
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

  const playAloud = useCallback((text, index) => {
    if (!canUseSpeechSynthesis()) {
      setError('Text-to-speech is not supported in this browser.')
      return
    }
    setError('')
    stopSpeaking()
    setTtsIdx(index)
    speakText(text, { lang: voiceLang, onEnd: () => setTtsIdx(null), onError: () => setTtsIdx(null) })
  }, [voiceLang])

  function handleImageAttach(event) {
    const file = event.target.files?.[0]
    if (!file) return
    const reader = new FileReader()
    reader.onload = () => {
      setAttachedImage({
        data: String(reader.result || ''),
        mime: file.type || 'image/jpeg',
        name: file.name,
      })
    }
    reader.readAsDataURL(file)
  }

  async function handleSend(next = message) {
    const outgoing = next.trim() || (attachedImage ? 'Analyze this uploaded image as an Airbnb investment/listing asset.' : '')
    if (!outgoing) return
    stopListening()
    stopSpeaking()
    setTtsIdx(null)
    setLoading(true)
    setError('')
    const userMsg = { role: 'user', content: attachedImage ? `${outgoing}\n\n[Image attached: ${attachedImage.name}]` : outgoing }
    setMessage('')
    try {
      const imagePayload = attachedImage
        ? { image_data: attachedImage.data, image_mime: attachedImage.mime, image_name: attachedImage.name }
        : {}
      const res = await sendAssistantMessage({ message: outgoing, session_id: sessionId, language: voiceLang, ...imagePayload }, token)
      setSessionId(res.session_id)
      if (res.role) setActiveRole(res.role)
      const assistantMsg = { role: 'assistant', content: res.answer, insights: res.insights, sources: res.sources, intent: res.intent, generator: res.generator }
      setMessages((current) => {
        const nextMessages = [...current, userMsg, assistantMsg]
        if (autoRead && canUseSpeechSynthesis()) {
          const i = nextMessages.length - 1
          queueMicrotask(() => {
            setTtsIdx(i)
            speakText(res.answer, { lang: voiceLang, onEnd: () => setTtsIdx(null), onError: () => setTtsIdx(null) })
          })
        }
        return nextMessages
      })
      setAttachedImage(null)
    } catch (err) {
      setMessages((current) => [...current, userMsg])
      setError(formatApiDetail(err?.response?.data?.detail) || 'Assistant unavailable.')
    } finally {
      setLoading(false)
    }
  }

  const sttOk = canUseSpeechRecognition()
  const ttsOk = canUseSpeechSynthesis()

  return (
    <div className="page-enter grid min-h-[calc(100vh-118px)] gap-5 xl:grid-cols-[310px,1fr,340px]">
      <aside className="hidden rounded-[30px] border border-slate-200 bg-white/90 p-5 shadow-soft backdrop-blur-xl xl:block">
        <div className="flex items-center gap-3">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#ff385c]">
            <Sparkles className="h-5 w-5" />
          </div>
          <div>
            <p className="text-xs uppercase tracking-[0.24em] text-rose-600">Advisor mode</p>
            <p className="font-semibold text-slate-950 capitalize">{activeRole}</p>
          </div>
        </div>

        <div className="mt-6 rounded-[24px] border border-slate-200 bg-slate-50 p-4">
          <p className="text-xs font-semibold uppercase tracking-[0.24em] text-slate-400">Capabilities</p>
          <div className="mt-4 space-y-3 text-sm text-slate-600">
            {['ROI estimation', 'Risk assessment', 'City comparison', 'Pricing strategy', 'Demand trends', 'Opportunity scoring'].map((item) => (
              <div key={item} className="flex items-center gap-3">
                <span className="h-2 w-2 rounded-full bg-rose-600" />
                {item}
              </div>
            ))}
          </div>
        </div>

        <div className="mt-5">
          <p className="mb-3 text-xs font-semibold uppercase tracking-[0.24em] text-slate-400">Investment prompts</p>
          <div className="premium-scroll max-h-[520px] space-y-2 overflow-y-auto pr-1">
            {suggestions.map((item) => (
              <button key={item.question} onClick={() => handleSend(item.question)} className="w-full rounded-[20px] border border-slate-200 bg-white p-4 text-left transition hover:border-rose-200 hover:bg-rose-50">
                <span className="text-[11px] font-bold uppercase tracking-[0.18em] text-rose-600">{item.category}</span>
                <p className="mt-2 text-sm leading-6 text-slate-700">{item.question}</p>
              </button>
            ))}
          </div>
        </div>
      </aside>

      <main className="flex min-h-[740px] flex-col overflow-hidden rounded-[32px] border border-slate-200 bg-white/92 shadow-soft backdrop-blur-xl">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 px-5 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#ff385c]/18 text-[#ff8aa0]">
              <Brain className="h-6 w-6" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-slate-950">AI Investor Assistant</h1>
              <p className="text-sm text-slate-500">Conversational Airbnb investment intelligence</p>
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <label className="flex items-center gap-2 rounded-full border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-600">
              <input type="checkbox" checked={autoRead} onChange={(event) => setAutoRead(event.target.checked)} className="accent-[#ff385c]" />
              Auto-read
            </label>
            <select className="rounded-full border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-700 outline-none" value={voiceLang} onChange={(event) => setVoiceLang(event.target.value)}>
              <option value="en-US">English</option>
              <option value="fr-FR">French</option>
              <option value="ar-TN">Arabic TN</option>
              <option value="ar-SA">Arabic</option>
            </select>
            <button onClick={clearConversation} className="inline-flex items-center gap-2 rounded-full border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-50">
              <Trash2 className="h-4 w-4" />
              Clear
            </button>
          </div>
        </div>

        <div className="premium-scroll flex-1 space-y-5 overflow-y-auto bg-slate-50/60 p-5">
          {messages.map((msg, index) => (
            <div key={`${msg.role}-${index}`} className={`flex gap-3 ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              {msg.role === 'assistant' && <div className="mt-1 flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[#ff385c]/18 text-[#ff8aa0]"><Bot className="h-4 w-4" /></div>}
              <div className={`relative max-w-[78%] rounded-[24px] px-5 py-4 text-sm leading-7 ${msg.role === 'user' ? 'bg-rose-600 text-white shadow-lg shadow-rose-600/20' : 'border border-slate-200 bg-white text-slate-700'}`}>
                {msg.role === 'assistant' && (msg.intent || msg.generator) && !msg.welcome && (
                  <div className="mb-3 flex flex-wrap gap-2">
                    {msg.generator && <span className="rounded-full bg-[#35d7c5]/12 px-2 py-1 text-[10px] font-bold uppercase tracking-[0.14em] text-[#35d7c5]">{msg.generator}</span>}
                    {msg.intent && msg.intent !== 'default' && <span className="rounded-full bg-[#ff385c]/12 px-2 py-1 text-[10px] font-bold uppercase tracking-[0.14em] text-[#ff8aa0]">{msg.intent.replace(/_/g, ' ')}</span>}
                  </div>
                )}
                <p className="whitespace-pre-wrap"><RichAnswer text={msg.content} /></p>
                {msg.insights?.length > 0 && (
                  <div className="mt-4 space-y-2 border-t border-white/10 pt-3">
                    {msg.insights.map((insight) => <p key={insight} className="text-xs text-white/55">{insight}</p>)}
                  </div>
                )}
                {ttsOk && msg.role === 'assistant' && (
                  <button className={`absolute right-3 top-3 rounded-full p-1.5 transition ${ttsIdx === index ? 'bg-[#ff385c] text-white' : 'bg-black/18 text-white/45 hover:text-white'}`} onClick={() => playAloud(msg.content, index)} title="Read aloud">
                    <Volume2 className="h-3.5 w-3.5" />
                  </button>
                )}
              </div>
            </div>
          ))}
          {loading && (
            <div className="flex gap-3">
              <div className="mt-1 flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[#ff385c]/18 text-[#ff8aa0]"><Bot className="h-4 w-4" /></div>
              <div className="flex items-center gap-2 rounded-[24px] border border-white/10 bg-white/9 px-5 py-4">
                <span className="h-2 w-2 animate-bounce rounded-full bg-[#ff385c]" />
                <span className="h-2 w-2 animate-bounce rounded-full bg-[#ff385c] [animation-delay:120ms]" />
                <span className="h-2 w-2 animate-bounce rounded-full bg-[#ff385c] [animation-delay:240ms]" />
              </div>
            </div>
          )}
          <div ref={scrollRef} />
        </div>

        {error && <div className="mx-5 mb-3 rounded-2xl border border-[#ff385c]/30 bg-[#ff385c]/12 px-4 py-3 text-sm text-[#ffb3c1]">{error}</div>}

        <div className="border-t border-slate-200 p-4">
          {attachedImage && (
            <div className="mb-3 flex items-center gap-3 rounded-[20px] border border-rose-200 bg-rose-50 p-3">
              <img src={attachedImage.data} alt="Attached upload" className="h-16 w-20 rounded-2xl object-cover" />
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-semibold text-slate-900">{attachedImage.name}</p>
                <p className="text-xs text-slate-500">Will be analyzed with your next message.</p>
              </div>
              <button type="button" onClick={() => setAttachedImage(null)} className="rounded-full bg-white p-2 text-slate-500">
                <X className="h-4 w-4" />
              </button>
            </div>
          )}
          {speechInterim && <p className="mb-2 text-xs text-emerald-700">Listening: {speechInterim}</p>}
          <div className="flex gap-3">
            <input
              ref={inputRef}
              className="min-w-0 flex-1 rounded-2xl border border-slate-200 bg-white px-4 py-4 text-sm text-slate-900 outline-none placeholder:text-slate-400 focus:border-rose-600"
              value={message}
              onChange={(event) => setMessage(event.target.value)}
              onKeyDown={(event) => { if (event.key === 'Enter' && !event.shiftKey) { event.preventDefault(); handleSend() } }}
              placeholder={listening ? 'Listening...' : 'Ask about markets, ROI, risks, pricing, or investment strategy...'}
            />
            <label className="flex h-14 w-14 shrink-0 cursor-pointer items-center justify-center rounded-2xl border border-slate-200 bg-white text-slate-600 transition hover:bg-slate-50">
              <ImagePlus className="h-5 w-5" />
              <input type="file" accept="image/*" className="hidden" onChange={handleImageAttach} />
            </label>
            <button onClick={toggleListening} disabled={!sttOk || loading} className={`flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl border border-slate-200 transition disabled:opacity-40 ${listening ? 'bg-rose-600 text-white animate-[pulse-glow_1.4s_infinite]' : 'bg-white text-slate-600 hover:bg-slate-50'}`}>
              {listening ? <MicOff className="h-5 w-5" /> : <Mic className="h-5 w-5" />}
            </button>
            <button onClick={() => handleSend()} disabled={loading || (!message.trim() && !attachedImage)} className="flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl bg-rose-600 text-white shadow-lg shadow-rose-600/25 transition hover:bg-rose-700 disabled:cursor-not-allowed disabled:opacity-45">
              <Send className="h-5 w-5" />
            </button>
          </div>
        </div>
      </main>

      <aside className="hidden rounded-[30px] border border-white/10 bg-[#061d21]/76 p-5 shadow-soft backdrop-blur-xl xl:block">
        <div className="text-center">
          <p className="text-xs font-semibold uppercase tracking-[0.28em] text-[#35d7c5]">Virtual consultant</p>
          <h2 className="mt-2 text-2xl font-bold text-white">Ava Capital</h2>
          <p className="mt-2 text-sm text-white/55">Multilingual Airbnb investment advisor</p>
        </div>

        <div className="relative mx-auto mt-8 h-[360px] w-full max-w-[260px]">
          <div className="absolute inset-x-0 bottom-0 h-52 rounded-[42px] bg-[#35d7c5]/12 blur-2xl" />
          <div className="relative mx-auto h-[340px] w-[220px] animate-[alive-float_5s_ease-in-out_infinite]">
            <div className="absolute left-1/2 top-0 h-28 w-28 -translate-x-1/2 rounded-[42%] bg-gradient-to-b from-white to-[#d9fbff] shadow-[0_0_70px_rgba(53,215,197,0.32)]">
              <span className="absolute left-8 top-12 h-2 w-3 rounded-full bg-[#061315] animate-[blink_4s_infinite]" />
              <span className="absolute right-8 top-12 h-2 w-3 rounded-full bg-[#061315] animate-[blink_4s_infinite]" />
              <span className={`absolute left-1/2 top-[76px] w-9 -translate-x-1/2 bg-[#ff385c] ${loading || ttsIdx != null ? 'animate-[talk_0.45s_infinite]' : 'h-1.5 rounded-full'}`} />
            </div>
            <div className="absolute left-1/2 top-[104px] h-56 w-40 -translate-x-1/2 rounded-t-[52px] rounded-b-[30px] bg-gradient-to-b from-white via-[#eff8f8] to-[#b8e8eb]">
              <div className="mx-auto mt-7 h-[72px] w-10 rounded-full bg-[#061315]" />
              <div className="absolute left-1/2 top-28 h-24 w-28 -translate-x-1/2 rounded-[28px] border border-[#ff385c]/25 bg-[#ff385c]/10" />
            </div>
            <div className="absolute left-0 top-36 h-32 w-10 rotate-12 rounded-full bg-[#eff8f8]" />
            <div className="absolute right-0 top-36 h-32 w-10 -rotate-12 rounded-full bg-[#eff8f8]" />
          </div>
        </div>

        <div className="mt-5 rounded-[24px] border border-white/10 bg-black/18 p-4">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-[0.2em] text-white/45">Voice system</span>
            <span className="h-2 w-2 rounded-full bg-[#35d7c5]" />
          </div>
          <div className="mt-4 space-y-2 text-sm text-white/62">
            <p className="flex items-center gap-2"><Mic className="h-4 w-4 text-[#35d7c5]" /> {sttOk ? 'Voice input ready' : 'Voice input unavailable'}</p>
            <p className="flex items-center gap-2"><Volume2 className="h-4 w-4 text-[#35d7c5]" /> {ttsOk ? 'Voice output ready' : 'Voice output unavailable'}</p>
            <p className="flex items-center gap-2"><History className="h-4 w-4 text-[#35d7c5]" /> Session memory enabled</p>
          </div>
        </div>

        <div className="mt-5 grid grid-cols-2 gap-3">
          {[
            ['Confidence', '86%'],
            ['Risk level', 'Medium'],
            ['Data mode', 'Live'],
            ['Signal', 'ROI'],
          ].map(([label, value]) => (
            <div key={label} className="rounded-[20px] border border-white/10 bg-white/7 p-4">
              <p className="text-[11px] uppercase tracking-[0.18em] text-white/42">{label}</p>
              <p className="mt-2 font-bold text-white">{value}</p>
            </div>
          ))}
        </div>
      </aside>
    </div>
  )
}
