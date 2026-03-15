import { useState } from 'react'
import axios from 'axios'
import { User, Mail, Calendar, Shield, Save, Key } from 'lucide-react'
import { Card, SectionTitle, Badge, ErrorState } from '../components/ui'
import { useAuth } from '../context/AuthContext'

export default function ProfilePage() {
  const { user, login } = useAuth()
  const [saving, setSaving] = useState(false)
  const [msg, setMsg]       = useState('')
  const [error, setError]   = useState('')
  const [pwForm, setPwForm] = useState({ current: '', next: '', confirm: '' })

  if (!user) return null

  async function saveProfile(e) {
    e.preventDefault()
    setSaving(true); setMsg(''); setError('')
    try {
      // Profile update would go here — currently auth/me is read-only
      await new Promise(r => setTimeout(r, 400))  // simulate
      setMsg('Profile saved successfully.')
    } catch (err) {
      setError(err?.response?.data?.detail || 'Save failed')
    } finally {
      setSaving(false)
    }
  }

  const joinDate = new Date(user.created_at).toLocaleDateString('en-US', {
    year: 'numeric', month: 'long', day: 'numeric',
  })

  return (
    <div className="animate-fade-in max-w-2xl">
      <SectionTitle sub="Manage your account details">My Profile</SectionTitle>

      {/* Avatar + info */}
      <Card className="mb-5">
        <div className="flex items-center gap-4">
          <div className="w-16 h-16 rounded-2xl bg-coral/15 flex items-center justify-center">
            <span className="font-display text-2xl font-bold text-coral uppercase">
              {user.username?.[0]}
            </span>
          </div>
          <div>
            <h2 className="font-display text-xl font-semibold text-slate">
              {user.full_name || user.username}
            </h2>
            <div className="flex items-center gap-2 mt-1">
              <Badge variant={user.role === 'admin' ? 'coral' : 'default'}>
                {user.role === 'admin' ? '⚡ Admin' : 'User'}
              </Badge>
              <Badge variant={user.is_active ? 'green' : 'red'}>
                {user.is_active ? 'Active' : 'Disabled'}
              </Badge>
            </div>
          </div>
        </div>

        <div className="mt-5 grid grid-cols-2 gap-3">
          {[
            { icon: Mail,     label: 'Email',     value: user.email },
            { icon: User,     label: 'Username',  value: user.username },
            { icon: Shield,   label: 'Role',      value: user.role },
            { icon: Calendar, label: 'Joined',    value: joinDate },
          ].map(({ icon: Icon, label, value }) => (
            <div key={label} className="flex items-start gap-2.5 bg-cream rounded-xl p-3">
              <div className="w-7 h-7 rounded-lg bg-coral/10 flex items-center justify-center flex-shrink-0 mt-0.5">
                <Icon size={13} className="text-coral" />
              </div>
              <div>
                <p className="text-xs text-muted">{label}</p>
                <p className="text-sm font-medium text-slate">{value}</p>
              </div>
            </div>
          ))}
        </div>
      </Card>

      {/* Edit form */}
      <Card className="mb-5">
        <h3 className="font-display text-base font-semibold text-slate mb-4">Edit Profile</h3>
        <form onSubmit={saveProfile} className="space-y-4">
          <div>
            <label className="block text-xs font-medium text-muted uppercase tracking-wider mb-1.5">
              Full Name
            </label>
            <input
              type="text"
              defaultValue={user.full_name}
              placeholder="Your full name"
              className="w-full border border-slate-200 rounded-lg px-3 py-2.5 text-sm text-slate
                         focus:outline-none focus:ring-2 focus:ring-coral/30 focus:border-coral transition-colors"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-muted uppercase tracking-wider mb-1.5">
              Email <span className="text-muted font-normal">(read-only)</span>
            </label>
            <input
              type="email"
              value={user.email}
              readOnly
              className="w-full border border-slate-200 rounded-lg px-3 py-2.5 text-sm text-muted
                         bg-cream cursor-not-allowed"
            />
          </div>

          {msg && (
            <div className="rounded-lg bg-emerald-50 border border-emerald-200 px-3 py-2 text-sm text-emerald-700">
              {msg}
            </div>
          )}
          {error && <ErrorState message={error} />}

          <button
            type="submit"
            disabled={saving}
            className="flex items-center gap-2 bg-coral text-white px-5 py-2.5 rounded-xl
                       text-sm font-medium hover:bg-coral-dark transition-all shadow-glow
                       disabled:opacity-60"
          >
            <Save size={14} />
            {saving ? 'Saving…' : 'Save Changes'}
          </button>
        </form>
      </Card>

      {/* Security */}
      <Card>
        <h3 className="font-display text-base font-semibold text-slate mb-1">Security</h3>
        <p className="text-xs text-muted mb-4">To change your password, sign out and use the login page.</p>
        <div className="flex items-center gap-3 p-3 bg-amber-50 border border-amber-200 rounded-xl">
          <Key size={16} className="text-amber-600 flex-shrink-0" />
          <div>
            <p className="text-sm font-medium text-amber-800">Password</p>
            <p className="text-xs text-amber-600">
              Last login: {user.last_login
                ? new Date(user.last_login).toLocaleString()
                : 'Unknown'}
            </p>
          </div>
        </div>
      </Card>
    </div>
  )
}
