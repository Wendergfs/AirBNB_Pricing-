import { useEffect, useMemo, useRef, useState } from 'react'
import { Bell, CheckCheck, LogOut, Search, Sparkles, UserCircle2 } from 'lucide-react'
import { useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../../context/useAuth'
import { fetchMyNotifications, fetchReferenceData, markAllNotificationsRead, markNotificationRead } from '../../utils/api'
import { Badge } from '../ui'

function useClickAway(ref, handler) {
  useEffect(() => {
    function onPointerDown(event) {
      if (ref.current && !ref.current.contains(event.target)) {
        handler()
      }
    }
    document.addEventListener('mousedown', onPointerDown)
    return () => document.removeEventListener('mousedown', onPointerDown)
  }, [ref, handler])
}

export default function WorkspaceHeader() {
  const navigate = useNavigate()
  const location = useLocation()
  const { user, token, logout } = useAuth()
  const [referenceData, setReferenceData] = useState(null)
  const [notifications, setNotifications] = useState([])
  const [search, setSearch] = useState('')
  const [searchOpen, setSearchOpen] = useState(false)
  const [notificationsOpen, setNotificationsOpen] = useState(false)
  const [accountOpen, setAccountOpen] = useState(false)
  const searchRef = useRef(null)
  const notificationsRef = useRef(null)
  const accountRef = useRef(null)

  useClickAway(searchRef, () => setSearchOpen(false))
  useClickAway(notificationsRef, () => setNotificationsOpen(false))
  useClickAway(accountRef, () => setAccountOpen(false))

  useEffect(() => {
    fetchReferenceData().then(setReferenceData).catch(() => {})
  }, [])

  useEffect(() => {
    if (!token) return
    fetchMyNotifications(token).then(setNotifications).catch(() => {})
  }, [token, location.pathname])

  const searchOptions = useMemo(() => {
    const pageOptions = [
      { id: 'overview', label: 'Executive overview', hint: 'Open the main dashboard', to: '/dashboard', tags: ['overview', 'dashboard', 'home'] },
      { id: 'assistant', label: 'AI assistant', hint: 'Open pricing copilot', to: '/assistant', tags: ['assistant', 'chat', 'copilot'] },
      { id: 'profile', label: 'My profile', hint: 'Edit account and workspace details', to: '/profile', tags: ['profile', 'account', 'settings'] },
    ]
    if (user?.role === 'host' || user?.role === 'admin') {
      pageOptions.push({ id: 'host', label: 'Host studio', hint: 'Manage listings and pricing', to: '/host', tags: ['host', 'listings', 'portfolio'] })
    }
    if (user?.role === 'investor' || user?.role === 'admin') {
      pageOptions.push({ id: 'investor', label: 'Investor lab', hint: 'Compare zones and returns', to: '/investor', tags: ['investor', 'roi', 'markets'] })
    }
    if (user?.role === 'admin') {
      pageOptions.push({ id: 'admin', label: 'Admin control', hint: 'Operate users and system health', to: '/admin', tags: ['admin', 'users', 'system'] })
    }

    const cityOptions = (referenceData?.markets || []).map((market) => ({
      id: `city-${market.city}`,
      label: market.city,
      hint: `Open ${market.city} market intelligence`,
      to: `/dashboard?city=${encodeURIComponent(market.city)}`,
      tags: [market.city.toLowerCase(), 'city', 'market'],
    }))
    return [...pageOptions, ...cityOptions]
  }, [referenceData, user])

  const filteredSearchOptions = useMemo(() => {
    const query = search.trim().toLowerCase()
    if (!query) return searchOptions.slice(0, 8)
    return searchOptions.filter((item) => {
      const haystack = [item.label, item.hint, ...(item.tags || [])].join(' ').toLowerCase()
      return haystack.includes(query)
    }).slice(0, 8)
  }, [search, searchOptions])

  const unreadCount = notifications.filter((item) => !item.is_read).length

  async function handleNotificationClick(notification) {
    if (!notification.is_read && token) {
      try {
        const updated = await markNotificationRead(notification.id, token)
        setNotifications((current) => current.map((item) => (item.id === updated.id ? updated : item)))
      } catch {
        return
      }
    }
    setNotificationsOpen(false)
    if (notification.category === 'property') {
      navigate('/host')
      return
    }
    navigate('/dashboard')
  }

  async function handleReadAll() {
    if (!token || !unreadCount) return
    await markAllNotificationsRead(token)
    setNotifications((current) => current.map((item) => ({ ...item, is_read: true })))
  }

  function handleSearchNavigate(option) {
    setSearch(option.label)
    setSearchOpen(false)
    navigate(option.to)
  }

  return (
    <header className="sticky top-0 z-20 border-b border-slate-200/70 bg-white/90 backdrop-blur">
      <div className="mx-auto flex max-w-[1600px] items-center gap-4 px-5 py-4 md:px-8">
        <button className="flex items-center gap-3" onClick={() => navigate('/dashboard')}>
          <div className="flex h-11 w-11 items-center justify-center rounded-full bg-rose-500 text-white shadow-lg shadow-rose-500/20">
            <Sparkles className="h-5 w-5" />
          </div>
          <div className="text-left">
            <p className="text-xs font-semibold uppercase tracking-[0.35em] text-rose-500">StaySense</p>
            <p className="text-sm font-medium text-slate-500">Airbnb-style pricing intelligence</p>
          </div>
        </button>

        <div ref={searchRef} className="relative mx-auto hidden min-w-[320px] max-w-xl flex-1 lg:block">
          <div className="flex items-center gap-3 rounded-full border border-slate-200 bg-white px-4 py-3 shadow-sm">
            <Search className="h-4 w-4 text-slate-400" />
            <input
              value={search}
              onFocus={() => setSearchOpen(true)}
              onChange={(event) => {
                setSearch(event.target.value)
                setSearchOpen(true)
              }}
              onKeyDown={(event) => {
                if (event.key === 'Enter' && filteredSearchOptions[0]) {
                  event.preventDefault()
                  handleSearchNavigate(filteredSearchOptions[0])
                }
              }}
              placeholder="Search workspaces, cities, or tools"
              className="w-full bg-transparent text-sm text-slate-700 outline-none placeholder:text-slate-400"
            />
          </div>
          {searchOpen && (
            <div className="absolute inset-x-0 top-[calc(100%+12px)] rounded-[24px] border border-slate-200 bg-white p-3 shadow-soft">
              {filteredSearchOptions.length ? (
                <div className="space-y-1">
                  {filteredSearchOptions.map((item) => (
                    <button
                      key={item.id}
                      className="flex w-full items-start justify-between rounded-2xl px-3 py-3 text-left transition hover:bg-slate-50"
                      onClick={() => handleSearchNavigate(item)}
                    >
                      <div>
                        <p className="text-sm font-semibold text-slate-900">{item.label}</p>
                        <p className="mt-1 text-xs text-slate-500">{item.hint}</p>
                      </div>
                    </button>
                  ))}
                </div>
              ) : (
                <p className="px-3 py-3 text-sm text-slate-500">No result matches this search.</p>
              )}
            </div>
          )}
        </div>

        <div className="ml-auto flex items-center gap-3">
          <div ref={notificationsRef} className="relative">
            <button
              type="button"
              onClick={() => {
                setNotificationsOpen((current) => !current)
                setAccountOpen(false)
              }}
              className="relative hidden h-11 w-11 items-center justify-center rounded-full border border-slate-200 text-slate-500 transition hover:bg-slate-50 md:flex"
            >
              <Bell className="h-4 w-4" />
              {unreadCount ? (
                <span className="absolute -right-1 -top-1 inline-flex min-h-[20px] min-w-[20px] items-center justify-center rounded-full bg-rose-500 px-1 text-[11px] font-semibold text-white">
                  {unreadCount}
                </span>
              ) : null}
            </button>
            {notificationsOpen && (
              <div className="absolute right-0 top-[calc(100%+12px)] z-30 w-[360px] rounded-[24px] border border-slate-200 bg-white p-4 shadow-soft">
                <div className="flex items-center justify-between gap-3">
                  <div>
                    <p className="text-sm font-semibold text-slate-900">Notifications</p>
                    <p className="text-xs text-slate-500">{unreadCount} unread item(s)</p>
                  </div>
                  <button
                    type="button"
                    onClick={handleReadAll}
                    className="inline-flex items-center gap-2 rounded-full px-3 py-1.5 text-xs font-semibold text-slate-600 transition hover:bg-slate-50 disabled:opacity-50"
                    disabled={!unreadCount}
                  >
                    <CheckCheck className="h-4 w-4" />
                    Mark all read
                  </button>
                </div>
                <div className="mt-4 space-y-2">
                  {notifications.length ? notifications.map((notification) => (
                    <button
                      key={notification.id}
                      type="button"
                      onClick={() => handleNotificationClick(notification)}
                      className={`w-full rounded-2xl border px-4 py-3 text-left transition ${
                        notification.is_read ? 'border-slate-200 bg-white' : 'border-rose-200 bg-rose-50/60'
                      }`}
                    >
                      <div className="flex items-center justify-between gap-3">
                        <p className="text-sm font-semibold text-slate-900">{notification.title}</p>
                        <Badge tone={notification.severity === 'critical' ? 'danger' : notification.severity === 'warning' ? 'warning' : 'accent'}>
                          {notification.severity}
                        </Badge>
                      </div>
                      <p className="mt-2 text-xs text-slate-500">{notification.message}</p>
                    </button>
                  )) : (
                    <p className="rounded-2xl border border-dashed border-slate-200 px-4 py-6 text-sm text-slate-500">
                      No notifications yet.
                    </p>
                  )}
                </div>
              </div>
            )}
          </div>

          <div ref={accountRef} className="relative">
            <button
              type="button"
              onClick={() => {
                setAccountOpen((current) => !current)
                setNotificationsOpen(false)
              }}
              className="flex items-center gap-3 rounded-full border border-slate-200 bg-white px-3 py-2 shadow-sm"
            >
              <div className="flex h-10 w-10 items-center justify-center rounded-full bg-slate-900 text-sm font-semibold text-white">
                {(user?.full_name || user?.username || 'S').slice(0, 1).toUpperCase()}
              </div>
              <div className="hidden text-left md:block">
                <p className="text-sm font-semibold text-slate-900">{user?.full_name || user?.username}</p>
                <p className="text-xs text-slate-500">{user?.email}</p>
              </div>
              <Badge tone="accent">{user?.role || 'guest'}</Badge>
            </button>

            {accountOpen && (
              <div className="absolute right-0 top-[calc(100%+12px)] z-30 w-[260px] rounded-[24px] border border-slate-200 bg-white p-3 shadow-soft">
                <button
                  type="button"
                  onClick={() => {
                    setAccountOpen(false)
                    navigate('/profile')
                  }}
                  className="flex w-full items-center gap-3 rounded-2xl px-3 py-3 text-left text-sm text-slate-700 transition hover:bg-slate-50"
                >
                  <UserCircle2 className="h-4 w-4" />
                  <span>Check profile</span>
                </button>
                <button
                  type="button"
                  onClick={() => {
                    logout()
                    navigate('/')
                  }}
                  className="flex w-full items-center gap-3 rounded-2xl px-3 py-3 text-left text-sm text-slate-700 transition hover:bg-slate-50"
                >
                  <LogOut className="h-4 w-4" />
                  <span>Logout</span>
                </button>
              </div>
            )}
          </div>
        </div>
      </div>
    </header>
  )
}
