import { useState, useRef, useEffect } from 'react'
import axios from 'axios'
import { MessageCircle, Send, X, RefreshCw, Bot, User, Lightbulb } from 'lucide-react'
import { clsx } from 'clsx'
import { useAsync } from '../hooks/useAsync'

const fetchSuggestions = () => axios.get('/api/v1/chat/suggestions').then(r => r.data)

const CATEGORY_COLORS = {
  Tunisia:     'bg-emerald-100 text-emerald-700',
  Amenities:   'bg-blue-100 text-blue-700',
  Global:      'bg-purple-100 text-purple-700',
  Seasonality: 'bg-amber-100 text-amber-700',
  Platform:    'bg-slate-100 text-slate-600',
  Strategy:    'bg-rose-100 text-rose-700',
}

function MessageBubble({ msg }) {
  const isUser = msg.role === 'user'
  return (
    <div className={clsx('flex gap-2.5 mb-4', isUser ? 'flex-row-reverse' : 'flex-row')}>
      <div className={clsx(
        'w-7 h-7 rounded-full flex items-center justify-center flex-shrink-0 mt-0.5',
        isUser ? 'bg-coral' : 'bg-slate-100'
      )}>
        {isUser
          ? <User size={14} className="text-white" />
          : <Bot size={14} className="text-slate" />}
      </div>
      <div className={clsx(
        'max-w-[82%] rounded-2xl px-4 py-2.5 text-sm leading-relaxed',
        isUser
          ? 'bg-coral text-white rounded-tr-sm'
          : 'bg-white border border-slate-100 text-slate rounded-tl-sm shadow-sm'
      )}>
        {msg.content}
        {msg.sources && msg.sources.length > 0 && (
          <div className="mt-2 pt-2 border-t border-slate-100 flex flex-wrap gap-1">
            {msg.sources.map(s => (
              <span key={s.id} className="text-xs bg-slate-50 text-muted px-2 py-0.5 rounded-full">
                {s.title}
              </span>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

function TypingIndicator() {
  return (
    <div className="flex gap-2.5 mb-4">
      <div className="w-7 h-7 rounded-full bg-slate-100 flex items-center justify-center flex-shrink-0">
        <Bot size={14} className="text-slate" />
      </div>
      <div className="bg-white border border-slate-100 rounded-2xl rounded-tl-sm px-4 py-3 shadow-sm">
        <div className="flex gap-1 items-center">
          {[0,1,2].map(i => (
            <span key={i} className="w-1.5 h-1.5 rounded-full bg-muted animate-bounce"
              style={{ animationDelay: `${i * 150}ms` }} />
          ))}
        </div>
      </div>
    </div>
  )
}

export default function ChatbotPage() {
  const [messages,   setMessages]   = useState([
    { role: 'assistant', content: "Hi! I'm your Airbnb pricing assistant 🏠 I can help you with pricing strategies for Tunisia and global cities, amenity impact, seasonal trends, and how to use this platform. What would you like to know?" }
  ])
  const [input,      setInput]      = useState('')
  const [loading,    setLoading]    = useState(false)
  const [sessionId,  setSessionId]  = useState(null)
  const messagesEnd = useRef(null)

  const { data: suggestions } = useAsync(fetchSuggestions)

  useEffect(() => {
    messagesEnd.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, loading])

  async function sendMessage(text) {
    const msg = text || input.trim()
    if (!msg || loading) return
    setInput('')

    setMessages(prev => [...prev, { role: 'user', content: msg }])
    setLoading(true)

    try {
      const res = await axios.post('/api/v1/chat/message', {
        message: msg,
        session_id: sessionId,
      })
      setSessionId(res.data.session_id)
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: res.data.answer,
        sources: res.data.sources,
      }])
    } catch (e) {
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: "Sorry, I couldn't process that right now. Please try again.",
      }])
    } finally {
      setLoading(false)
    }
  }

  async function clearChat() {
    if (sessionId) {
      await axios.delete(`/api/v1/chat/session/${sessionId}`).catch(() => {})
    }
    setSessionId(null)
    setMessages([{
      role: 'assistant',
      content: "Chat cleared! How can I help you with Airbnb pricing today?",
    }])
  }

  const groupedSuggestions = suggestions
    ? Object.entries(
        suggestions.reduce((acc, s) => {
          if (!acc[s.category]) acc[s.category] = []
          acc[s.category].push(s)
          return acc
        }, {})
      )
    : []

  return (
    <div className="animate-fade-in h-full">
      <div className="flex items-center justify-between mb-5">
        <div>
          <h1 className="font-display text-2xl font-semibold text-slate flex items-center gap-2">
            <MessageCircle size={22} className="text-coral" />
            AI Pricing Assistant
          </h1>
          <p className="text-sm text-muted mt-0.5">Powered by RAG — ask anything about Airbnb pricing</p>
        </div>
        <button onClick={clearChat}
          className="flex items-center gap-1.5 text-sm text-muted hover:text-coral transition-colors">
          <RefreshCw size={14} /> Clear chat
        </button>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-5 h-[calc(100vh-220px)] min-h-[500px]">

        {/* Chat window */}
        <div className="xl:col-span-2 bg-white rounded-xl2 border border-slate-100 shadow-card flex flex-col overflow-hidden">

          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-5 bg-cream/30">
            {messages.map((msg, i) => <MessageBubble key={i} msg={msg} />)}
            {loading && <TypingIndicator />}
            <div ref={messagesEnd} />
          </div>

          {/* Input */}
          <div className="p-4 border-t border-slate-100 bg-white">
            <div className="flex gap-2">
              <input
                type="text"
                value={input}
                onChange={e => setInput(e.target.value)}
                onKeyDown={e => e.key === 'Enter' && !e.shiftKey && sendMessage()}
                placeholder="Ask about pricing in Tunisia, seasons, amenities…"
                disabled={loading}
                className="flex-1 border border-slate-200 rounded-xl px-4 py-2.5 text-sm text-slate
                           focus:outline-none focus:ring-2 focus:ring-coral/30 focus:border-coral
                           transition-colors disabled:opacity-50 bg-white"
              />
              <button onClick={() => sendMessage()} disabled={loading || !input.trim()}
                className="w-10 h-10 flex items-center justify-center bg-coral text-white rounded-xl
                           hover:bg-coral-dark active:scale-95 transition-all disabled:opacity-40
                           shadow-glow flex-shrink-0">
                <Send size={15} />
              </button>
            </div>
            <p className="text-xs text-muted mt-2 text-center">
              Answers are based on platform data · Tunisia dataset · Inside Airbnb
            </p>
          </div>
        </div>

        {/* Suggestions sidebar */}
        <div className="flex flex-col gap-4 overflow-y-auto">
          <div className="bg-white rounded-xl2 border border-slate-100 shadow-card p-4">
            <div className="flex items-center gap-2 mb-3">
              <Lightbulb size={15} className="text-coral" />
              <p className="text-sm font-medium text-slate">Suggested Questions</p>
            </div>
            <div className="space-y-4">
              {groupedSuggestions.map(([category, items]) => (
                <div key={category}>
                  <span className={clsx(
                    'text-xs font-medium px-2 py-0.5 rounded-full mb-2 inline-block',
                    CATEGORY_COLORS[category] || 'bg-slate-100 text-slate-600'
                  )}>
                    {category}
                  </span>
                  <div className="space-y-1.5">
                    {items.map((s, i) => (
                      <button key={i} onClick={() => sendMessage(s.question)} disabled={loading}
                        className="w-full text-left text-xs text-slate hover:text-coral hover:bg-coral/5
                                   px-3 py-2 rounded-lg border border-transparent hover:border-coral/20
                                   transition-all leading-snug disabled:opacity-40">
                        {s.question}
                      </button>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="bg-coral/5 border border-coral/20 rounded-xl2 p-4 text-xs text-muted leading-relaxed">
            <p className="font-medium text-coral mb-1">About this assistant</p>
            <p>Uses TF-IDF retrieval over a knowledge base built from the Tunisia dataset (10k listings) + global city statistics. Answers are augmented by Claude AI when an API key is configured.</p>
          </div>
        </div>
      </div>
    </div>
  )
}
