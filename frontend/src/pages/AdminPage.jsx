import { useEffect, useMemo, useState } from 'react'
import { AlertTriangle, Bot, Gauge, ShieldCheck, UserCog } from 'lucide-react'
import { Area, AreaChart, Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Badge, Button, Card, EmptyState, LoadingState, SectionTitle } from '../components/ui'
import { useAuth } from '../context/useAuth'
import { fetchAdminOverview, fetchAdminUsers, updateAdminUser } from '../utils/api'

function formatApiDetail(detail) {
  if (detail == null) return 'Request failed'
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) return detail.map((item) => (typeof item === 'object' && item?.msg ? item.msg : JSON.stringify(item))).join(' - ')
  if (typeof detail === 'object' && detail?.message) return String(detail.message)
  return 'Request failed'
}

const marketSignals = [
  { city: 'Barcelona', demand: 84, occupancy: 78, saturation: 'High', score: 74, risk: 'Regulatory pressure increasing' },
  { city: 'Lisbon', demand: 88, occupancy: 81, saturation: 'Medium', score: 86, risk: 'Supply growth watch' },
  { city: 'Berlin', demand: 69, occupancy: 64, saturation: 'Medium', score: 71, risk: 'Demand softness detected' },
  { city: 'Madrid', demand: 82, occupancy: 76, saturation: 'Low', score: 83, risk: 'Healthy growth pattern' },
]

const aiTrend = [
  { month: 'Jan', confidence: 81, drift: 7 },
  { month: 'Feb', confidence: 83, drift: 6 },
  { month: 'Mar', confidence: 85, drift: 5 },
  { month: 'Apr', confidence: 84, drift: 6 },
  { month: 'May', confidence: 87, drift: 4 },
]

export default function AdminPage() {
  const { token, user: authUser } = useAuth()
  const [overview, setOverview] = useState(null)
  const [users, setUsers] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [userActionError, setUserActionError] = useState('')
  const [savingUserId, setSavingUserId] = useState(null)

  async function load() {
    setLoading(true)
    setError('')
    try {
      const [overviewPayload, usersPayload] = await Promise.all([fetchAdminOverview(token), fetchAdminUsers(token)])
      setOverview(overviewPayload)
      setUsers(usersPayload)
      setUserActionError('')
    } catch (err) {
      setError(formatApiDetail(err?.response?.data?.detail) || 'Unable to load the admin command center.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [token])

  async function promoteToInvestor(userId) {
    setUserActionError('')
    setSavingUserId(userId)
    try {
      await updateAdminUser(userId, { role: 'investor' }, token)
      await load()
    } catch (err) {
      setUserActionError(formatApiDetail(err?.response?.data?.detail))
    } finally {
      setSavingUserId(null)
    }
  }

  async function promoteToHost(userId) {
    setUserActionError('')
    setSavingUserId(userId)
    try {
      await updateAdminUser(userId, { role: 'host' }, token)
      await load()
    } catch (err) {
      setUserActionError(formatApiDetail(err?.response?.data?.detail))
    } finally {
      setSavingUserId(null)
    }
  }

  async function toggleUser(user) {
    setUserActionError('')
    setSavingUserId(user.id)
    try {
      await updateAdminUser(user.id, { is_active: !user.is_active }, token)
      await load()
    } catch (err) {
      setUserActionError(formatApiDetail(err?.response?.data?.detail))
    } finally {
      setSavingUserId(null)
    }
  }

  const userMix = useMemo(() => {
    const hostLike = (role) => role === 'host' || role === 'user'
    return {
      admins: users.filter((user) => user.role === 'admin').length,
      hosts: users.filter((user) => hostLike(user.role)).length,
      investors: users.filter((user) => user.role === 'investor').length,
      disabled: users.filter((user) => !user.is_active).length,
    }
  }, [users])

  const platformSeries = useMemo(() => {
    const total = users.length || 1
    return [
      { label: 'Admins', value: userMix.admins },
      { label: 'Hosts', value: userMix.hosts },
      { label: 'Investors', value: userMix.investors },
      { label: 'Disabled', value: userMix.disabled },
      { label: 'Active', value: Math.max(total - userMix.disabled, 0) },
    ]
  }, [users.length, userMix])

  if (loading && !overview) return <LoadingState label="Loading admin command center..." />

  return (
    <div className="admin-light space-y-6 page-enter">
      <section className="relative overflow-hidden rounded-[38px] border border-white/10 bg-[#061d21]/84 p-7 shadow-soft backdrop-blur-xl md:p-9">
        <div className="absolute inset-0 surface-grid opacity-60" />
        <div className="relative z-10 flex flex-col gap-6 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.32em] text-[#35d7c5]">Admin command center</p>
            <h1 className="mt-3 max-w-4xl font-display text-4xl text-white md:text-5xl">Supervise markets, users, AI systems, and platform risk.</h1>
            <p className="mt-4 max-w-3xl text-sm leading-6 text-white/62">
              Enterprise-grade monitoring for the Staylytics AI ecosystem: global Airbnb intelligence, AI confidence, abnormal market behavior, API usage, and user governance.
            </p>
          </div>
          <div className="grid min-w-[300px] grid-cols-2 gap-3">
            <div className="rounded-[22px] border border-white/10 bg-white/8 p-4">
              <p className="text-[11px] uppercase tracking-[0.2em] text-white/42">AI health</p>
              <p className="mt-2 text-2xl font-bold text-[#35d7c5]">97%</p>
            </div>
            <div className="rounded-[22px] border border-white/10 bg-white/8 p-4">
              <p className="text-[11px] uppercase tracking-[0.2em] text-white/42">Market alerts</p>
              <p className="mt-2 text-2xl font-bold text-[#ff8aa0]">12</p>
            </div>
          </div>
        </div>
      </section>

      <SectionTitle
        eyebrow="Live platform analytics"
        title="Operational overview"
        description="Usage, activity, AI telemetry, and recent prediction signals from the platform backend."
      />

      {error ? <EmptyState title="Admin workspace unavailable" description={error} /> : null}

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {(overview?.kpis || []).map((item) => (
          <Card key={item.label} className="surface-grid">
            <p className="text-xs font-semibold uppercase tracking-[0.25em] text-white/45">{item.label}</p>
            <p className="mt-3 text-3xl font-semibold text-white">{item.value}</p>
            <p className="mt-2 text-sm text-white/55">{item.helper}</p>
          </Card>
        ))}
      </div>

      <div className="grid gap-6 xl:grid-cols-[1.15fr,0.85fr]">
        <Card>
          <div className="flex items-start justify-between gap-4">
            <div>
              <p className="text-sm font-semibold text-white">Global market intelligence</p>
              <p className="mt-1 text-sm text-white/52">Demand, occupancy, saturation, and opportunity scoring across key Airbnb markets.</p>
            </div>
            <Badge tone="accent">Live scan</Badge>
          </div>
          <div className="mt-5 overflow-x-auto">
            <table className="min-w-full text-left text-sm">
              <thead className="text-white/42">
                <tr>
                  <th className="px-3 py-3 font-medium">City</th>
                  <th className="px-3 py-3 font-medium">Demand</th>
                  <th className="px-3 py-3 font-medium">Occupancy</th>
                  <th className="px-3 py-3 font-medium">Saturation</th>
                  <th className="px-3 py-3 font-medium">Score</th>
                  <th className="px-3 py-3 font-medium">Executive insight</th>
                </tr>
              </thead>
              <tbody>
                {marketSignals.map((row) => (
                  <tr key={row.city} className="border-t border-white/10">
                    <td className="px-3 py-4 font-semibold text-white">{row.city}</td>
                    <td className="px-3 py-4 text-white/70">{row.demand}%</td>
                    <td className="px-3 py-4 text-white/70">{row.occupancy}%</td>
                    <td className="px-3 py-4"><Badge tone={row.saturation === 'High' ? 'danger' : row.saturation === 'Medium' ? 'warning' : 'success'}>{row.saturation}</Badge></td>
                    <td className="px-3 py-4 font-semibold text-[#35d7c5]">{row.score}/100</td>
                    <td className="px-3 py-4 text-white/55">{row.risk}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>

        <Card>
          <div className="flex items-start gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-[#ff385c]/15 text-[#ff8aa0]">
              <Bot className="h-5 w-5" />
            </div>
            <div>
              <p className="text-sm font-semibold text-white">AI executive insights</p>
              <p className="mt-1 text-sm text-white/52">Generated summaries for operator review.</p>
            </div>
          </div>
          <div className="mt-5 space-y-3">
            {[
              ['Barcelona demand increased by 14%', 'Demand is rising, but regulation pressure keeps investment risk elevated.'],
              ['Lisbon market becoming saturated', 'Supply growth is accelerating in high-yield districts.'],
              ['Berlin occupancy dropped by 8%', 'Demand softness may require pricing intervention for hosts.'],
            ].map(([title, text]) => (
              <div key={title} className="rounded-[22px] border border-white/10 bg-white/7 p-4">
                <p className="font-semibold text-white">{title}</p>
                <p className="mt-2 text-sm leading-6 text-white/55">{text}</p>
              </div>
            ))}
          </div>
        </Card>
      </div>

      <div className="grid gap-6 xl:grid-cols-3">
        <Card className="xl:col-span-2">
          <p className="text-sm font-semibold text-white">AI model performance</p>
          <div className="mt-5 h-72">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={aiTrend}>
                <defs>
                  <linearGradient id="aiConfidenceFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#35d7c5" stopOpacity={0.4} />
                    <stop offset="95%" stopColor="#35d7c5" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                <XAxis dataKey="month" tick={{ fill: 'rgba(255,255,255,0.55)', fontSize: 11 }} />
                <YAxis tick={{ fill: 'rgba(255,255,255,0.55)', fontSize: 11 }} />
                <Tooltip contentStyle={{ background: '#061d21', border: '1px solid rgba(255,255,255,0.12)', borderRadius: 16, color: '#fff' }} />
                <Area type="monotone" dataKey="confidence" stroke="#35d7c5" fill="url(#aiConfidenceFill)" strokeWidth={2.5} />
                <Area type="monotone" dataKey="drift" stroke="#ff385c" fill="transparent" strokeWidth={2.5} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card>
          <p className="text-sm font-semibold text-white">User role distribution</p>
          <div className="mt-5 h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={platformSeries}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                <XAxis dataKey="label" tick={{ fill: 'rgba(255,255,255,0.55)', fontSize: 10 }} />
                <YAxis tick={{ fill: 'rgba(255,255,255,0.55)', fontSize: 11 }} />
                <Tooltip contentStyle={{ background: '#061d21', border: '1px solid rgba(255,255,255,0.12)', borderRadius: 16, color: '#fff' }} />
                <Bar dataKey="value" fill="#ff385c" radius={[10, 10, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      <div className="grid gap-6 xl:grid-cols-[0.9fr,1.1fr]">
        <Card>
          <p className="text-sm font-semibold text-white">AI and API monitoring</p>
          <div className="mt-4 space-y-3">
            {(overview?.system_metrics || []).map((metric) => (
              <div key={metric.name} className="flex items-center justify-between rounded-[22px] border border-white/10 bg-white/7 px-4 py-3">
                <div>
                  <p className="font-semibold text-white">{metric.name}</p>
                  <p className="text-sm text-white/52">{metric.value}</p>
                </div>
                <Badge tone={metric.status === 'healthy' ? 'success' : 'warning'}>{metric.status}</Badge>
              </div>
            ))}
            {(!overview?.system_metrics || overview.system_metrics.length === 0) && (
              <p className="text-sm text-white/52">No system metrics available yet.</p>
            )}
          </div>
        </Card>

        <Card>
          <p className="text-sm font-semibold text-white">Recent prediction activity</p>
          <div className="mt-4 space-y-3">
            {(overview?.recent_predictions || []).map((row) => (
              <div key={row.id} className="rounded-[22px] border border-white/10 bg-white/7 p-4">
                <p className="font-semibold text-white">{row.city} - {row.zone || 'Core zone'}</p>
                <p className="mt-1 text-sm text-white/52">
                  Price {row.predicted_price} - Occupancy {(row.occupancy_rate * 100).toFixed(1)}% - Score {row.competitiveness_score}
                </p>
              </div>
            ))}
            {(!overview?.recent_predictions || overview.recent_predictions.length === 0) && (
              <p className="text-sm text-white/52">No recent predictions available yet.</p>
            )}
          </div>
        </Card>
      </div>

      <Card>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-sm font-semibold text-white">User management</p>
            <p className="mt-1 text-sm text-white/52">Activate, disable, and reassign users without touching database tools.</p>
          </div>
          <div className="flex gap-2">
            {[
              { label: 'Admins', value: userMix.admins, icon: ShieldCheck },
              { label: 'Hosts', value: userMix.hosts, icon: UserCog },
              { label: 'Investors', value: userMix.investors, icon: Gauge },
              { label: 'Disabled', value: userMix.disabled, icon: AlertTriangle },
            ].map(({ label, value, icon: Icon }) => (
              <div key={label} className="hidden items-center gap-2 rounded-full border border-white/10 bg-white/7 px-3 py-2 text-xs text-white/62 md:flex">
                <Icon className="h-3.5 w-3.5 text-[#35d7c5]" />
                {label}: <span className="font-bold text-white">{value}</span>
              </div>
            ))}
          </div>
        </div>

        {userActionError ? <p className="mt-4 rounded-2xl border border-[#ff385c]/30 bg-[#ff385c]/12 px-4 py-3 text-sm text-[#ffb3c1]">{userActionError}</p> : null}

        <div className="mt-5 overflow-x-auto">
          <table className="min-w-full text-left text-sm">
            <thead className="text-white/42">
              <tr>
                <th className="px-3 py-3 font-medium">User</th>
                <th className="px-3 py-3 font-medium">Role</th>
                <th className="px-3 py-3 font-medium">Status</th>
                <th className="px-3 py-3 font-medium">Actions</th>
              </tr>
            </thead>
            <tbody>
              {users.map((user) => {
                const isSelf = authUser != null && Number(user.id) === Number(authUser.id)
                const busy = savingUserId === user.id
                const canChangeRole = !isSelf && user.role !== 'admin'
                const showSetInvestor = canChangeRole && (user.role === 'host' || user.role === 'user')
                const showSetHost = canChangeRole && user.role === 'investor'
                return (
                  <tr key={user.id} className="border-t border-white/10">
                    <td className="px-3 py-4">
                      <p className="font-semibold text-white">{user.full_name || user.username}</p>
                      <p className="text-white/45">{user.email}</p>
                    </td>
                    <td className="px-3 py-4 capitalize text-white/70">{user.role}</td>
                    <td className="px-3 py-4">
                      <Badge tone={user.is_active ? 'success' : 'danger'}>{user.is_active ? 'active' : 'disabled'}</Badge>
                    </td>
                    <td className="px-3 py-4">
                      {isSelf ? (
                        <p className="text-sm text-white/45">Signed-in account. Use another admin to change this row.</p>
                      ) : (
                        <div className="flex flex-wrap gap-2">
                          {showSetInvestor ? <Button type="button" tone="secondary" onClick={() => promoteToInvestor(user.id)} disabled={busy}>{busy ? 'Updating...' : 'Set investor'}</Button> : null}
                          {showSetHost ? <Button type="button" tone="secondary" onClick={() => promoteToHost(user.id)} disabled={busy}>{busy ? 'Updating...' : 'Set host'}</Button> : null}
                          <Button type="button" tone="secondary" onClick={() => toggleUser(user)} disabled={busy}>{busy ? 'Updating...' : (user.is_active ? 'Disable' : 'Enable')}</Button>
                        </div>
                      )}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  )
}
