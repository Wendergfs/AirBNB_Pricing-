import { NavLink, useNavigate } from 'react-router-dom'
import {
  LayoutDashboard, Sparkles, BarChart3, MapPin,
  TrendingUp, Home, DollarSign, MessageCircle,
  Shield, LogOut, User, ChevronDown,
} from 'lucide-react'
import { useAuth } from '../../context/AuthContext'
import { useState } from 'react'

const NAV = [
  { to: '/',           icon: LayoutDashboard, label: 'Overview' },
  { to: '/predict',    icon: Sparkles,         label: 'Price Predictor' },
  { to: '/trends',     icon: TrendingUp,        label: 'Price Trends' },
  { to: '/price-gap',  icon: BarChart3,          label: 'Price Gap' },
  { to: '/revenue',    icon: DollarSign,         label: 'Revenue' },
  { to: '/geographic', icon: MapPin,             label: 'Geographic' },
  { to: '/listings',   icon: Home,               label: 'Listings' },
]

export default function Sidebar() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [userMenuOpen, setUserMenuOpen] = useState(false)

  function handleLogout() {
    logout()
    navigate('/auth')
  }

  return (
    <aside className="fixed inset-y-0 left-0 w-64 bg-white border-r border-slate-100 flex flex-col z-30">
      <div className="px-5 py-5 border-b border-slate-100">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-coral flex items-center justify-center shadow-glow animate-pulse-glow flex-shrink-0">
            <Home size={17} className="text-white" />
          </div>
          <div>
            <p className="font-display font-bold text-slate text-sm leading-tight">Smart Pricing</p>
            <p className="text-xs text-muted">Airbnb AI Platform</p>
          </div>
        </div>
      </div>

      <nav className="flex-1 px-3 py-3 space-y-0.5 overflow-y-auto">
        {NAV.map(({ to, icon: Icon, label }) => (
          <NavLink key={to} to={to} end={to === '/'}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all duration-150 ${
                isActive ? 'bg-coral/10 text-coral' : 'text-muted hover:bg-cream hover:text-slate'
              }`
            }>
            {({ isActive }) => (
              <>
                <Icon size={16} className={isActive ? 'text-coral' : 'text-muted'} strokeWidth={isActive ? 2.2 : 1.8} />
                {label}
                {isActive && <span className="ml-auto w-1.5 h-1.5 rounded-full bg-coral" />}
              </>
            )}
          </NavLink>
        ))}

        <div className="my-2 border-t border-slate-100" />

        <NavLink to="/tunisia"
          className={({ isActive }) =>
            `flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all duration-150 ${
              isActive ? 'bg-coral/10 text-coral' : 'text-muted hover:bg-cream hover:text-slate'
            }`
          }>
          {({ isActive }) => (
            <>
              <span className="text-sm leading-none">🇹🇳</span>
              Tunisia Market
              {isActive && <span className="ml-auto w-1.5 h-1.5 rounded-full bg-coral" />}
            </>
          )}
        </NavLink>

        <NavLink to="/chat"
          className={({ isActive }) =>
            `flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all duration-150 ${
              isActive ? 'bg-coral/10 text-coral' : 'text-muted hover:bg-cream hover:text-slate'
            }`
          }>
          {({ isActive }) => (
            <>
              <MessageCircle size={16} className={isActive ? 'text-coral' : 'text-muted'} strokeWidth={isActive ? 2.2 : 1.8} />
              AI Assistant
              <span className="ml-auto text-xs bg-emerald-100 text-emerald-700 px-1.5 py-0.5 rounded-full font-medium">RAG</span>
            </>
          )}
        </NavLink>

        {user?.role === 'admin' && (
          <>
            <div className="my-2 border-t border-slate-100" />
            <NavLink to="/admin"
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all duration-150 ${
                  isActive ? 'bg-coral/10 text-coral' : 'text-muted hover:bg-cream hover:text-slate'
                }`
              }>
              {({ isActive }) => (
                <>
                  <Shield size={16} className={isActive ? 'text-coral' : 'text-muted'} strokeWidth={isActive ? 2.2 : 1.8} />
                  Admin Panel
                  {isActive && <span className="ml-auto w-1.5 h-1.5 rounded-full bg-coral" />}
                </>
              )}
            </NavLink>
          </>
        )}
      </nav>

      <div className="border-t border-slate-100 p-3">
        {user ? (
          <div className="relative">
            <button onClick={() => setUserMenuOpen(o => !o)}
              className="w-full flex items-center gap-2.5 px-3 py-2 rounded-xl hover:bg-cream transition-colors text-left">
              <div className="w-8 h-8 rounded-full bg-coral/15 flex items-center justify-center flex-shrink-0">
                <span className="text-coral text-xs font-bold uppercase">
                  {user.username?.[0] || user.email?.[0]}
                </span>
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-xs font-medium text-slate truncate">{user.full_name || user.username}</p>
                <p className="text-xs text-muted capitalize">{user.role}</p>
              </div>
              <ChevronDown size={13} className={`text-muted transition-transform ${userMenuOpen ? 'rotate-180' : ''}`} />
            </button>
            {userMenuOpen && (
              <div className="absolute bottom-full left-0 right-0 mb-1 bg-white border border-slate-100 rounded-xl shadow-hover overflow-hidden">
                <div className="px-3 py-2 border-b border-slate-100">
                  <p className="text-xs text-muted">{user.email}</p>
                </div>
                <button onClick={() => { setUserMenuOpen(false); navigate("/profile") }}
                  className="w-full flex items-center gap-2 px-3 py-2.5 text-sm text-slate hover:bg-cream transition-colors">
                  <User size={14} /> My Profile
                </button>
                <button onClick={handleLogout}
                  className="w-full flex items-center gap-2 px-3 py-2.5 text-sm text-rose-600 hover:bg-rose-50 transition-colors">
                  <LogOut size={14} /> Sign out
                </button>
              </div>
            )}
          </div>
        ) : (
          <button onClick={() => navigate('/auth')}
            className="w-full flex items-center gap-2 px-3 py-2.5 text-sm text-muted hover:text-coral transition-colors rounded-xl hover:bg-cream">
            <User size={14} /> Sign in
          </button>
        )}
        <p className="text-xs text-muted px-3 mt-2">
          Inside Airbnb · <span className="text-coral">🇹🇳 Tunisia</span>
        </p>
      </div>
    </aside>
  )
}
