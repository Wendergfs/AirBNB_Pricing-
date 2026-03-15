import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { Home, LogIn, UserPlus, Eye, EyeOff, Shield } from 'lucide-react'

export default function AuthPage() {
  const [mode,    setMode]    = useState('login')
  const [form,    setForm]    = useState({ email:'', username:'', password:'', full_name:'', admin_code:'' })
  const [loading, setLoading] = useState(false)
  const [error,   setError]   = useState('')
  const [showPwd, setShowPwd] = useState(false)
  const { login, register }   = useAuth()
  const navigate              = useNavigate()

  const set = k => e => setForm(f => ({ ...f, [k]: e.target.value }))

  async function handleSubmit() {
    if (!form.email || !form.password) { setError('Email and password are required'); return }
    setLoading(true); setError('')
    try {
      if (mode === 'login') {
        await login(form.email, form.password)
      } else {
        if (!form.username) { setError('Username is required'); setLoading(false); return }
        await register(form.email, form.username, form.password, form.full_name, form.admin_code)
      }
      navigate('/')
    } catch (err) {
      setError(err?.response?.data?.detail || 'Something went wrong. Check your credentials.')
    } finally {
      setLoading(false)
    }
  }

  function switchMode(m) { setMode(m); setError(''); setForm({ email:'', username:'', password:'', full_name:'', admin_code:'' }) }

  return (
    <div className="min-h-screen bg-cream flex items-center justify-center p-4">
      <div className="w-full max-w-md">

        {/* Logo */}
        <div className="text-center mb-8">
          <div className="w-16 h-16 rounded-2xl bg-coral flex items-center justify-center mx-auto mb-4 shadow-glow">
            <Home size={28} className="text-white" />
          </div>
          <h1 className="font-display text-3xl font-bold text-slate">Smart Pricing AI</h1>
          <p className="text-muted text-sm mt-1">Global Airbnb Price Intelligence</p>
        </div>

        {/* Card */}
        <div className="bg-white rounded-xl2 border border-slate-100 shadow-card p-8 animate-fade-up">

          {/* Tabs */}
          <div className="flex rounded-xl bg-cream p-1 mb-6">
            {[['login','Sign In'],['register','Sign Up']].map(([m, label]) => (
              <button key={m} onClick={() => switchMode(m)}
                className={`flex-1 py-2.5 text-sm font-medium rounded-lg transition-all ${
                  mode === m ? 'bg-white text-coral shadow-sm' : 'text-muted hover:text-slate'
                }`}>
                {label}
              </button>
            ))}
          </div>

          <div className="space-y-4">

            {/* Email */}
            <div>
              <label className="block text-xs font-medium text-muted uppercase tracking-wider mb-1.5">Email</label>
              <input type="email" value={form.email} onChange={set('email')}
                placeholder="you@example.com"
                onKeyDown={e => e.key === 'Enter' && handleSubmit()}
                className="w-full border border-slate-200 rounded-lg px-3 py-2.5 text-sm
                           focus:outline-none focus:ring-2 focus:ring-coral/30 focus:border-coral transition-colors" />
            </div>

            {/* Username (register only) */}
            {mode === 'register' && (
              <div>
                <label className="block text-xs font-medium text-muted uppercase tracking-wider mb-1.5">Username</label>
                <input type="text" value={form.username} onChange={set('username')}
                  placeholder="yourname"
                  className="w-full border border-slate-200 rounded-lg px-3 py-2.5 text-sm
                             focus:outline-none focus:ring-2 focus:ring-coral/30 focus:border-coral transition-colors" />
              </div>
            )}

            {/* Full name (register only) */}
            {mode === 'register' && (
              <div>
                <label className="block text-xs font-medium text-muted uppercase tracking-wider mb-1.5">
                  Full Name <span className="text-muted font-normal normal-case">(optional)</span>
                </label>
                <input type="text" value={form.full_name} onChange={set('full_name')}
                  placeholder="Your Full Name"
                  className="w-full border border-slate-200 rounded-lg px-3 py-2.5 text-sm
                             focus:outline-none focus:ring-2 focus:ring-coral/30 focus:border-coral transition-colors" />
              </div>
            )}

            {/* Password */}
            <div>
              <label className="block text-xs font-medium text-muted uppercase tracking-wider mb-1.5">Password</label>
              <div className="relative">
                <input type={showPwd ? 'text' : 'password'} value={form.password} onChange={set('password')}
                  placeholder="••••••••"
                  onKeyDown={e => e.key === 'Enter' && handleSubmit()}
                  className="w-full border border-slate-200 rounded-lg px-3 py-2.5 pr-10 text-sm
                             focus:outline-none focus:ring-2 focus:ring-coral/30 focus:border-coral transition-colors" />
                <button type="button" onClick={() => setShowPwd(s => !s)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-muted hover:text-slate">
                  {showPwd ? <EyeOff size={15} /> : <Eye size={15} />}
                </button>
              </div>
            </div>

            {/* Admin code (register only) */}
            {mode === 'register' && (
              <div>
                <label className="block text-xs font-medium text-muted uppercase tracking-wider mb-1.5">
                  <Shield size={11} className="inline mr-1 text-coral" />
                  Admin Code <span className="text-muted font-normal normal-case">(leave empty for regular user)</span>
                </label>
                <input type="text" value={form.admin_code} onChange={set('admin_code')}
                  placeholder="Enter admin code to register as admin"
                  className="w-full border border-slate-200 rounded-lg px-3 py-2.5 text-sm
                             focus:outline-none focus:ring-2 focus:ring-coral/30 focus:border-coral transition-colors" />
                <p className="text-xs text-muted mt-1">Admin code: <span className="font-mono text-coral">ADMIN2024</span></p>
              </div>
            )}
          </div>

          {/* Error */}
          {error && (
            <div className="mt-4 rounded-lg bg-rose-50 border border-rose-200 px-3 py-2.5 text-sm text-rose-700">
              {error}
            </div>
          )}

          {/* Submit */}
          <button onClick={handleSubmit} disabled={loading}
            className="mt-5 w-full flex items-center justify-center gap-2 bg-coral text-white
                       font-medium py-3 rounded-xl hover:bg-coral-dark active:scale-[0.98]
                       transition-all shadow-glow disabled:opacity-60 disabled:cursor-not-allowed">
            {loading ? (
              <span className="w-5 h-5 border-2 border-white border-t-transparent rounded-full animate-spin" />
            ) : mode === 'login' ? (
              <><LogIn size={16} /> Sign In</>
            ) : (
              <><UserPlus size={16} /> Create Account</>
            )}
          </button>

          <p className="text-center text-xs text-muted mt-4">
            {mode === 'login' ? "Don't have an account? " : 'Already have an account? '}
            <button onClick={() => switchMode(mode === 'login' ? 'register' : 'login')}
              className="text-coral font-medium hover:underline">
              {mode === 'login' ? 'Sign up' : 'Sign in'}
            </button>
          </p>
        </div>

        {/* Quick reference */}
        <div className="mt-4 bg-white/70 rounded-xl border border-slate-100 px-4 py-3 text-xs text-muted">
          <p className="font-medium text-slate mb-1">Default admin account</p>
          <p>Email: <span className="font-mono text-coral">admin@airbnb-pricing.com</span></p>
          <p>Password: <span className="font-mono text-coral">Admin123!</span></p>
        </div>
      </div>
    </div>
  )
}
