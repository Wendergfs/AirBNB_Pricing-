import { useMemo, useState } from 'react'
import { Building2, Calendar, ImagePlus, Mail, Save, Shield, UserCircle2 } from 'lucide-react'
import { Badge, Button, Card, EmptyState, Input, SectionTitle } from '../components/ui'
import { useAuth } from '../context/useAuth'

export default function ProfilePage() {
  const { user, saveProfile, logout } = useAuth()
  const [saving, setSaving] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [form, setForm] = useState({
    full_name: user?.full_name || '',
    company: user?.company || '',
    avatar_url: user?.avatar_url || '',
  })

  const joinedAt = useMemo(() => {
    if (!user?.created_at) return 'Unknown'
    return new Date(user.created_at).toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' })
  }, [user])

  if (!user) {
    return <EmptyState title="Profile unavailable" description="Sign in again to load your workspace account." />
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setSaving(true)
    setMessage('')
    setError('')
    try {
      await saveProfile(form)
      setMessage('Profile updated successfully.')
    } catch (err) {
      setError(err?.response?.data?.detail || 'Unable to save your profile.')
    } finally {
      setSaving(false)
    }
  }

  function handleAvatarFile(event) {
    const file = event.target.files?.[0]
    if (!file) return
    const reader = new FileReader()
    reader.onload = () => {
      setForm((current) => ({ ...current, avatar_url: String(reader.result || '') }))
    }
    reader.readAsDataURL(file)
  }

  return (
    <div className="space-y-6 page-enter">
      <SectionTitle
        eyebrow="Account"
        title="Profile and workspace settings"
        description="Manage the identity and business details attached to your pricing workspace."
      />

      <div className="grid gap-6 xl:grid-cols-[0.95fr,1.05fr]">
        <Card>
          <div className="flex items-center gap-4">
            <div className="flex h-16 w-16 items-center justify-center overflow-hidden rounded-[22px] bg-rose-50 text-2xl font-semibold text-rose-500">
              {(form.avatar_url || user.avatar_url) ? (
                <img src={form.avatar_url || user.avatar_url} alt="" className="h-full w-full object-cover" />
              ) : (
                (user.full_name || user.username || 'S').slice(0, 1).toUpperCase()
              )}
            </div>
            <div>
              <p className="text-xl font-semibold text-slate-950">{user.full_name || user.username}</p>
              <div className="mt-2 flex flex-wrap items-center gap-2">
                <Badge tone="accent">{user.role}</Badge>
                <Badge tone={user.is_active ? 'success' : 'danger'}>{user.is_active ? 'active' : 'disabled'}</Badge>
              </div>
            </div>
          </div>

          <div className="mt-6 grid gap-3 md:grid-cols-2">
            {[
              { icon: Mail, label: 'Email', value: user.email },
              { icon: UserCircle2, label: 'Username', value: user.username },
              { icon: Building2, label: 'Company', value: user.company || 'Not set' },
              { icon: Calendar, label: 'Joined', value: joinedAt },
            ].map(({ icon: Icon, label, value }) => (
              <div key={label} className="rounded-2xl border border-slate-200 p-4">
                <div className="flex items-center gap-3">
                  <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-slate-100 text-slate-900">
                    <Icon className="h-4 w-4" />
                  </div>
                  <div className="min-w-0">
                    <p className="text-xs font-semibold uppercase tracking-[0.25em] text-slate-400">{label}</p>
                    <p className="mt-1 truncate text-sm font-medium text-slate-900">{value}</p>
                  </div>
                </div>
              </div>
            ))}
          </div>

          <div className="mt-6 rounded-2xl border border-slate-200 p-4">
            <div className="flex items-center gap-3">
              <Shield className="h-5 w-5 text-rose-500" />
              <div>
                <p className="text-sm font-semibold text-slate-900">Security</p>
                <p className="text-sm text-slate-500">
                  Last login: {user.last_login ? new Date(user.last_login).toLocaleString() : 'Not available yet'}
                </p>
              </div>
            </div>
          </div>
        </Card>

        <Card>
          <p className="text-sm font-semibold text-slate-900">Edit profile</p>
          <p className="mt-1 text-sm text-slate-500">Update the details used across portfolio, investor, and admin views.</p>

          <form className="mt-6 space-y-4" onSubmit={handleSubmit}>
            <label className="flex cursor-pointer items-center gap-4 rounded-[24px] border border-dashed border-rose-200 bg-rose-50/70 p-4 transition hover:bg-rose-50">
              <div className="flex h-16 w-16 items-center justify-center overflow-hidden rounded-2xl bg-white text-rose-600">
                {form.avatar_url ? <img src={form.avatar_url} alt="Profile preview" className="h-full w-full object-cover" /> : <ImagePlus className="h-6 w-6" />}
              </div>
              <div>
                <p className="text-sm font-semibold text-slate-900">Upload profile image</p>
                <p className="text-sm text-slate-500">This avatar appears in the workspace header and profile card.</p>
              </div>
              <input type="file" accept="image/*" className="hidden" onChange={handleAvatarFile} />
            </label>
            <Input
              label="Full name"
              value={form.full_name}
              onChange={(event) => setForm((current) => ({ ...current, full_name: event.target.value }))}
            />
            <Input label="Email" value={user.email} readOnly />
            <Input
              label="Company"
              value={form.company}
              onChange={(event) => setForm((current) => ({ ...current, company: event.target.value }))}
            />

            {message ? (
              <div className="rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-700">
                {message}
              </div>
            ) : null}
            {error ? (
              <div className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
                {error}
              </div>
            ) : null}

            <div className="flex flex-wrap gap-3">
              <Button tone="accent" type="submit" disabled={saving}>
                <span className="inline-flex items-center gap-2">
                  <Save className="h-4 w-4" />
                  {saving ? 'Saving...' : 'Save changes'}
                </span>
              </Button>
              <Button tone="secondary" type="button" onClick={logout}>
                Sign out from this workspace
              </Button>
            </div>
          </form>
        </Card>
      </div>
    </div>
  )
}
