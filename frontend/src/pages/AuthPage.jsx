import { useMemo, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { BarChart3, Brain, ShieldCheck, Sparkles, TrendingUp } from 'lucide-react'
import { useAuth } from '../context/useAuth'
import { consumeAuthReason, isSessionExpiredReason } from '../utils/authEvents'

function nextRoute(role) {
  if (role === 'admin') return '/admin'
  if (role === 'investor') return '/investor'
  if (role === 'host') return '/host'
  return '/dashboard'
}

export default function AuthPage() {
  const location = useLocation()
  const navigate = useNavigate()
  const { login, register } = useAuth()
  const isRegisterDefault = useMemo(() => new URLSearchParams(location.search).get('mode') === 'register', [location.search])
  const redirectedFrom = location.state?.from?.pathname
  const [mode, setMode] = useState(isRegisterDefault ? 'register' : 'login')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState(() => {
    const reason = consumeAuthReason()
    return isSessionExpiredReason(reason) ? 'Your session expired. Please sign in again.' : ''
  })
  const [form, setForm] = useState({ email: '', username: '', password: '', full_name: '', company: '', role_preference: 'host', admin_invite_code: '' })

  async function handleSubmit(event) {
    event.preventDefault()
    setSubmitting(true)
    setError('')
    try {
      if (mode === 'login') {
        const data = await login(form.email, form.password)
        navigate(redirectedFrom || nextRoute(data.user.role), { replace: true })
        return
      }
      const data = await register(form)
      navigate(redirectedFrom || nextRoute(data.user.role), { replace: true })
    } catch (err) {
      setError(err?.response?.data?.detail || 'Authentication failed.')
    } finally {
      setSubmitting(false)
    }
  }

  const set = (key) => (event) => setForm((current) => ({ ...current, [key]: event.target.value }))

  return (
    <div className="relative flex min-h-screen items-center justify-center overflow-hidden px-5 py-10 text-slate-950">
      <div className="absolute left-6 top-6 z-10 flex items-center gap-3 rounded-full border border-slate-200 bg-white/90 px-4 py-3 shadow-soft backdrop-blur-xl">
        <span className="flex h-10 w-10 items-center justify-center rounded-2xl bg-rose-600 text-white">
          <Sparkles className="h-5 w-5" />
        </span>
        <span className="font-semibold">Staylytics AI</span>
      </div>

      <div className="grid w-full max-w-[1180px] overflow-hidden rounded-[38px] border border-slate-200 bg-white/92 shadow-soft backdrop-blur-2xl lg:grid-cols-[0.95fr,1.05fr]">
        <section className="relative min-h-[650px] overflow-hidden border-r border-slate-200 bg-rose-50 p-8 md:p-10">
          <div className="absolute inset-0 surface-grid opacity-70" />
          <div className="relative z-10 flex h-full flex-col">
            <div className="inline-flex w-fit items-center gap-2 rounded-full border border-rose-200 bg-white px-4 py-2 text-xs font-semibold uppercase tracking-[0.22em] text-rose-600">
              <span className="h-2 w-2 rounded-full bg-rose-600" />
              Secure access
            </div>
            <h1 className="mt-8 max-w-xl font-display text-5xl leading-tight text-slate-950">
              Enter your AI-powered Airbnb intelligence workspace.
            </h1>
            <p className="mt-5 max-w-xl text-base leading-7 text-slate-600">
              Manage listings, compare markets, evaluate ROI, and supervise AI recommendations with a premium investor-grade experience.
            </p>

            <div className="mt-10 grid gap-3">
              {[
                { icon: TrendingUp, title: 'Host pricing studio', text: 'Simulate rates, occupancy, revenue, and seasonal demand.' },
                { icon: BarChart3, title: 'Investor analytics', text: 'Compare cities, detect undervalued zones, and score opportunities.' },
                { icon: ShieldCheck, title: 'Enterprise control', text: 'Role-based access, admin governance, and AI system oversight.' },
              ].map(({ icon: Icon, title, text }) => (
                <div key={title} className="flex gap-4 rounded-[24px] border border-slate-200 bg-white p-4 backdrop-blur-xl">
                  <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-rose-600 text-white">
                    <Icon className="h-5 w-5" />
                  </div>
                  <div>
                    <p className="font-semibold text-slate-950">{title}</p>
                    <p className="mt-1 text-sm leading-6 text-slate-600">{text}</p>
                  </div>
                </div>
              ))}
            </div>

            <div className="mt-auto rounded-[28px] border border-rose-200 bg-white p-5">
              <p className="text-xs font-semibold uppercase tracking-[0.24em] text-rose-600">Live AI signal</p>
              <p className="mt-3 text-sm leading-6 text-slate-600">
                "Madrid shows better liquidity, while Lisbon remains stronger for yield stability. Confidence: 86%."
              </p>
            </div>
          </div>
        </section>

        <section className="p-6 md:p-10">
          <div className="mx-auto max-w-[560px]">
            <div className="mb-8 flex rounded-full border border-slate-200 bg-slate-50 p-1">
              {['login', 'register'].map((item) => (
                <button
                  key={item}
                  type="button"
                  onClick={() => setMode(item)}
                  className={`flex-1 rounded-full px-4 py-3 text-sm font-semibold transition ${mode === item ? 'bg-rose-600 text-white shadow-lg shadow-rose-600/20' : 'text-slate-600 hover:text-slate-950'}`}
                >
                  {item === 'login' ? 'Sign in' : 'Create account'}
                </button>
              ))}
            </div>

            <div>
              <p className="text-xs font-bold uppercase tracking-[0.3em] text-rose-600">
                {mode === 'login' ? 'Welcome back' : 'Start your workspace'}
              </p>
              <h2 className="mt-3 font-display text-4xl text-slate-950">
                {mode === 'login' ? 'Sign in to Staylytics AI' : 'Create your investment command center'}
              </h2>
              <p className="mt-3 text-sm leading-6 text-slate-600">
                {mode === 'login'
                  ? 'Access dashboards, market maps, user workspaces, and the AI Investor Assistant.'
                  : 'Choose your role and launch a premium Airbnb intelligence workspace.'}
              </p>
            </div>

            {error && <div className="mt-6 rounded-2xl border border-[#ff385c]/30 bg-[#ff385c]/12 px-4 py-3 text-sm text-[#ffb3c1]">{error}</div>}

            <form className="mt-7 grid grid-cols-1 gap-4 md:grid-cols-2" onSubmit={handleSubmit}>
              <label className="md:col-span-2">
                <span className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-500">Email</span>
                <input className="mt-2 w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-slate-900 outline-none placeholder:text-slate-400 focus:border-rose-600" type="email" value={form.email} onChange={set('email')} placeholder="you@company.com" required />
              </label>

              {mode === 'register' && (
                <>
                  <label>
                    <span className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-500">Username</span>
                    <input className="mt-2 w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-slate-900 outline-none placeholder:text-slate-400 focus:border-rose-600" value={form.username} onChange={set('username')} placeholder="username" />
                  </label>
                  <label>
                    <span className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-500">Role</span>
                    <select className="mt-2 w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-slate-900 outline-none focus:border-rose-600" value={form.role_preference} onChange={set('role_preference')}>
                      <option value="host">Host</option>
                      <option value="investor">Investor</option>
                    </select>
                  </label>
                  <label>
                    <span className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-500">Full name</span>
                    <input className="mt-2 w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-slate-900 outline-none placeholder:text-slate-400 focus:border-rose-600" value={form.full_name} onChange={set('full_name')} placeholder="First Last" />
                  </label>
                  <label>
                    <span className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-500">Company</span>
                    <input className="mt-2 w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-slate-900 outline-none placeholder:text-slate-400 focus:border-rose-600" value={form.company} onChange={set('company')} placeholder="Company name" />
                  </label>
                  <label className="md:col-span-2">
                    <span className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-500">Admin invite code</span>
                    <input className="mt-2 w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-slate-900 outline-none placeholder:text-slate-400 focus:border-rose-600" value={form.admin_invite_code} onChange={set('admin_invite_code')} placeholder="Optional" />
                  </label>
                </>
              )}

              <label className="md:col-span-2">
                <span className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-500">Password</span>
                <input className="mt-2 w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-slate-900 outline-none placeholder:text-slate-400 focus:border-rose-600" type="password" value={form.password} onChange={set('password')} placeholder="Password" required />
              </label>

              <button type="submit" className="md:col-span-2 mt-2 inline-flex items-center justify-center gap-2 rounded-2xl bg-rose-600 px-5 py-4 text-sm font-bold text-white shadow-xl shadow-rose-600/20 transition hover:bg-rose-700 disabled:cursor-not-allowed disabled:opacity-60" disabled={submitting}>
                <Brain className="h-4 w-4" />
                {submitting ? (mode === 'login' ? 'Signing in...' : 'Creating account...') : (mode === 'login' ? 'Enter workspace' : 'Create workspace')}
              </button>
            </form>

            <p className="mt-6 text-center text-sm text-slate-500">
              {mode === 'login' ? 'No account yet?' : 'Already have an account?'}
              <button type="button" onClick={() => setMode(mode === 'login' ? 'register' : 'login')} className="ml-2 font-semibold text-rose-600">
                {mode === 'login' ? 'Create one' : 'Sign in'}
              </button>
            </p>
          </div>
        </section>
      </div>
    </div>
  )
}
