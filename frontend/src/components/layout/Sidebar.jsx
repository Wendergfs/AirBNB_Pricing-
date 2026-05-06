import { NavLink, useNavigate } from 'react-router-dom'
import { AreaChart, Bot, Building2, ChevronRight, LayoutDashboard, LogOut, Shield, TrendingUp, UserCircle2 } from 'lucide-react'
import { useAuth } from '../../context/useAuth'
import { Badge } from '../ui'

const baseNav = [
  { to: '/dashboard', label: 'Overview', icon: LayoutDashboard },
  { to: '/host', label: 'Host Studio', icon: Building2, roles: ['host', 'admin'] },
  { to: '/investor', label: 'Investor Lab', icon: TrendingUp, roles: ['investor', 'admin'] },
  { to: '/assistant', label: 'AI Assistant', icon: Bot },
  { to: '/profile', label: 'Profile', icon: UserCircle2 },
]

export default function Sidebar() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const navigation = baseNav.filter((item) => !item.roles || item.roles.includes(user?.role))

  return (
    <aside className="sticky top-[88px] hidden h-[calc(100vh-88px)] w-72 shrink-0 flex-col overflow-y-auto border-r border-slate-200/80 bg-transparent px-5 py-6 lg:flex">
      <button className="text-left" onClick={() => navigate('/dashboard')}>
        <div className="inline-flex h-12 w-12 items-center justify-center rounded-2xl bg-rose-500/10">
          <AreaChart className="h-6 w-6 text-rose-500" />
        </div>
        <p className="mt-5 text-xs font-semibold uppercase tracking-[0.4em] text-rose-500">Navigate</p>
        <h1 className="mt-2 font-display text-3xl leading-none text-slate-950">Pricing, maps, and portfolio control.</h1>
      </button>

      <div className="mt-8 rounded-[28px] border border-slate-200 bg-white p-4 shadow-soft">
        <p className="text-xs uppercase tracking-[0.3em] text-slate-400">Workspace</p>
        <p className="mt-3 text-lg font-semibold text-slate-950">{user?.full_name || user?.username}</p>
        <div className="mt-3 flex items-center gap-2">
          <Badge tone="accent">{user?.role || 'guest'}</Badge>
          <span className="truncate text-xs text-slate-500">{user?.email}</span>
        </div>
      </div>

      <nav className="mt-8 flex-1 space-y-2">
        {navigation.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) =>
              `group flex items-center gap-3 rounded-2xl px-4 py-3 text-sm transition ${
                isActive ? 'bg-slate-900 text-white shadow-lg shadow-slate-900/10' : 'text-slate-600 hover:bg-white hover:text-slate-950'
              }`
            }
          >
            <Icon className="h-4 w-4" />
            <span>{label}</span>
            <ChevronRight className="ml-auto h-4 w-4 opacity-50 transition group-hover:translate-x-0.5" />
          </NavLink>
        ))}
        {user?.role === 'admin' && (
          <NavLink
            to="/admin"
            className={({ isActive }) =>
              `group flex items-center gap-3 rounded-2xl px-4 py-3 text-sm transition ${
                isActive ? 'bg-rose-500 text-white shadow-lg shadow-rose-500/20' : 'text-slate-600 hover:bg-white hover:text-slate-950'
              }`
            }
          >
            <Shield className="h-4 w-4" />
            <span>Admin Control</span>
            <ChevronRight className="ml-auto h-4 w-4 opacity-50 transition group-hover:translate-x-0.5" />
          </NavLink>
        )}
      </nav>

      <div className="rounded-[28px] border border-slate-200 bg-white p-4 shadow-soft">
        <p className="text-xs uppercase tracking-[0.3em] text-slate-400">Quick access</p>
        <div className="mt-3 space-y-2 text-sm text-slate-600">
          <button className="flex w-full items-center justify-between rounded-2xl px-3 py-2 transition hover:bg-slate-50" onClick={() => navigate('/profile')}>
            <span>Open profile</span>
            <UserCircle2 className="h-4 w-4" />
          </button>
          <button className="flex w-full items-center justify-between rounded-2xl px-3 py-2 transition hover:bg-slate-50" onClick={() => navigate('/assistant')}>
            <span>Ask assistant</span>
            <Bot className="h-4 w-4" />
          </button>
        </div>
      </div>

      <button
        onClick={() => {
          logout()
          navigate('/')
        }}
        className="mt-6 flex items-center gap-3 rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm text-slate-600 transition hover:border-slate-300 hover:text-slate-950"
      >
        <LogOut className="h-4 w-4" />
        Sign out
      </button>
    </aside>
  )
}
