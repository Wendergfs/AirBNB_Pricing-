import { useMemo, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { ShieldCheck, Sparkles } from 'lucide-react'
import { useAuth } from '../context/useAuth'
import { Button, Card, Input, Select } from '../components/ui'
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
  const [form, setForm] = useState({
    email: '',
    username: '',
    password: '',
    full_name: '',
    company: '',
    role_preference: 'host',
    admin_invite_code: '',
  })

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

  return (
    <div className="min-h-screen px-5 py-6 md:px-8 lg:px-10">
      <div className="mx-auto grid max-w-7xl gap-6 lg:grid-cols-[1.02fr,0.98fr]">
        <section className="airbnb-hero rounded-[40px] px-8 py-10 text-white shadow-soft md:px-10">
          <div className="flex h-full flex-col justify-between">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.35em] text-white/75">StaySense Access</p>
              <h1 className="mt-5 max-w-2xl font-display text-5xl leading-tight md:text-6xl">
                Enter a pricing platform that feels closer to Airbnb than a dashboard kit.
              </h1>
              <p className="mt-5 max-w-xl text-white/85">
                Sign in to manage listings, compare zones, and generate explainable pricing recommendations with a clean premium interface.
              </p>
            </div>

            <div className="mt-10 grid gap-4">
              <div className="rounded-[28px] bg-white/12 p-5 backdrop-blur">
                <div className="flex items-center gap-3">
                  <Sparkles className="h-5 w-5" />
                  <p className="font-semibold">Host-ready experience</p>
                </div>
                <p className="mt-2 text-sm text-white/80">Listing gallery, pricing workbench, and a live neighborhood map.</p>
              </div>
              <div className="rounded-[28px] bg-white/12 p-5 backdrop-blur">
                <div className="flex items-center gap-3">
                  <ShieldCheck className="h-5 w-5" />
                  <p className="font-semibold">Protected workspace</p>
                </div>
                <p className="mt-2 text-sm text-white/80">JWT-backed access, role-aware routing, and persistent login across sessions.</p>
              </div>
            </div>
          </div>
        </section>

        <Card className="p-8 md:p-10">
          <div className="mx-auto max-w-xl">
            <div className="flex gap-2 rounded-full bg-slate-100 p-1">
              {['login', 'register'].map((item) => (
                <button
                  key={item}
                  type="button"
                  onClick={() => setMode(item)}
                  className={`flex-1 rounded-full px-4 py-3 text-sm font-semibold transition ${
                    mode === item ? 'bg-white text-slate-950 shadow-sm' : 'text-slate-500'
                  }`}
                >
                  {item === 'login' ? 'Sign in' : 'Create account'}
                </button>
              ))}
            </div>

            <div className="mt-8">
              <p className="text-xs font-semibold uppercase tracking-[0.3em] text-rose-500">
                {mode === 'login' ? 'Welcome back' : 'Launch your workspace'}
              </p>
              <h2 className="mt-3 text-4xl font-semibold text-slate-950">
                {mode === 'login' ? 'Sign in to StaySense' : 'Create a premium pricing workspace'}
              </h2>
              <p className="mt-3 text-sm text-slate-500">
                {mode === 'login'
                  ? 'Access your listings, dashboards, and AI assistant.'
                  : 'Choose your operating role and start with a production-style SaaS setup.'}
              </p>
            </div>

            {error && (
              <div className="mt-6 rounded-[24px] border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
                {error}
              </div>
            )}

            <form className="mt-6 grid gap-4 md:grid-cols-2" onSubmit={handleSubmit}>
              <Input label="Email" type="email" value={form.email} onChange={(event) => setForm((current) => ({ ...current, email: event.target.value }))} className="md:col-span-2" />
              {mode === 'register' && (
                <>
                  <Input label="Username" value={form.username} onChange={(event) => setForm((current) => ({ ...current, username: event.target.value }))} />
                  <Select label="Role" value={form.role_preference} onChange={(event) => setForm((current) => ({ ...current, role_preference: event.target.value }))}>
                    <option value="host">Host</option>
                    <option value="investor">Investor</option>
                  </Select>
                  <Input label="Full name" value={form.full_name} onChange={(event) => setForm((current) => ({ ...current, full_name: event.target.value }))} />
                  <Input label="Company" value={form.company} onChange={(event) => setForm((current) => ({ ...current, company: event.target.value }))} />
                  <Input label="Admin invite code" value={form.admin_invite_code} onChange={(event) => setForm((current) => ({ ...current, admin_invite_code: event.target.value }))} className="md:col-span-2" />
                </>
              )}
              <Input label="Password" type="password" value={form.password} onChange={(event) => setForm((current) => ({ ...current, password: event.target.value }))} className="md:col-span-2" />
              <div className="md:col-span-2">
                <Button tone="accent" type="submit" className="w-full" disabled={submitting}>
                  {submitting
                    ? (mode === 'login' ? 'Signing in...' : 'Creating account...')
                    : (mode === 'login' ? 'Access workspace' : 'Create workspace')}
                </Button>
              </div>
            </form>
          </div>
        </Card>
      </div>
    </div>
  )
}
