import { useState } from 'react'
import axios from 'axios'
import { Users, BarChart3, Shield, Trash2, RefreshCw, TrendingUp } from 'lucide-react'
import { Card, SectionTitle, LoadingState, ErrorState, Badge, KpiCard } from '../components/ui'
import { useAsync } from '../hooks/useAsync'

const fetchStats   = () => axios.get('/api/v1/admin/stats').then(r => r.data)
const fetchUsers   = () => axios.get('/api/v1/admin/users').then(r => r.data)
const fetchLogs    = () => axios.get('/api/v1/admin/prediction-logs?limit=20').then(r => r.data)

const ROLE_COLORS = { admin: 'coral', user: 'default' }

export default function AdminPage() {
  const [tab, setTab] = useState('overview')

  const { data: stats, loading: sLoad, error: sErr, refetch: rStats } = useAsync(fetchStats)
  const { data: users, loading: uLoad, error: uErr, refetch: rUsers } = useAsync(fetchUsers)
  const { data: logs,  loading: lLoad, error: lErr }                  = useAsync(fetchLogs)

  async function toggleRole(user) {
    const newRole = user.role === 'admin' ? 'user' : 'admin'
    await axios.patch(`/api/v1/admin/users/${user.id}`, { role: newRole })
    rUsers()
  }

  async function toggleActive(user) {
    await axios.patch(`/api/v1/admin/users/${user.id}`, { is_active: !user.is_active })
    rUsers()
  }

  async function deleteUser(id) {
    if (!confirm('Delete this user?')) return
    await axios.delete(`/api/v1/admin/users/${id}`)
    rUsers()
  }

  const TABS = [
    { id: 'overview', label: 'Overview',    Icon: BarChart3 },
    { id: 'users',    label: 'Users',       Icon: Users     },
    { id: 'logs',     label: 'Pred. Logs',  Icon: TrendingUp },
  ]

  return (
    <div className="animate-fade-in">
      <SectionTitle sub="Platform administration — users, stats, and prediction logs">
        Admin Panel
      </SectionTitle>

      {/* Tab bar */}
      <div className="flex gap-1 mb-6 bg-cream rounded-xl p-1 w-fit">
        {TABS.map(({ id, label, Icon }) => (
          <button key={id} onClick={() => setTab(id)}
            className={`flex items-center gap-2 px-4 py-2 text-sm font-medium rounded-lg transition-all ${
              tab === id ? 'bg-white text-coral shadow-sm' : 'text-muted hover:text-slate'
            }`}>
            <Icon size={14} /> {label}
          </button>
        ))}
      </div>

      {/* Overview tab */}
      {tab === 'overview' && (
        sLoad ? <LoadingState /> : sErr ? <ErrorState message={sErr} /> : stats && (
          <>
            <div className="grid grid-cols-2 xl:grid-cols-4 gap-4 mb-6">
              <KpiCard label="Total Users"     value={stats.users.total}       icon={Users}     sub={`${stats.users.active} active`} />
              <KpiCard label="New this week"   value={stats.users.recent_signups_7d} icon={TrendingUp} delay="delay-100" />
              <KpiCard label="Total Listings"  value={stats.listings.total.toLocaleString()} icon={BarChart3} delay="delay-200" />
              <KpiCard label="Total Predictions" value={stats.predictions.total.toLocaleString()} icon={Shield} delay="delay-300" />
            </div>

            <div className="grid grid-cols-2 gap-4">
              <Card>
                <h3 className="font-display text-base font-semibold text-slate mb-3">User Breakdown</h3>
                {[
                  ['Total registered', stats.users.total],
                  ['Active accounts',  stats.users.active],
                  ['Admin users',      stats.users.admins],
                  ['New (7 days)',     stats.users.recent_signups_7d],
                ].map(([k, v]) => (
                  <div key={k} className="flex justify-between py-2 border-b border-slate-50 last:border-0 text-sm">
                    <span className="text-muted">{k}</span>
                    <span className="font-semibold text-slate">{v}</span>
                  </div>
                ))}
              </Card>

              <Card>
                <h3 className="font-display text-base font-semibold text-slate mb-3">Top Predicted Cities</h3>
                {stats.predictions.top_cities.map((c, i) => (
                  <div key={c.city} className="flex items-center justify-between py-2 border-b border-slate-50 last:border-0">
                    <div className="flex items-center gap-2">
                      <span className="w-5 h-5 rounded-full bg-coral/10 text-coral text-xs flex items-center justify-center font-bold">{i+1}</span>
                      <span className="text-sm text-slate">{c.city}</span>
                    </div>
                    <span className="text-xs font-mono bg-coral/10 text-coral px-2 py-0.5 rounded-full">{c.count}</span>
                  </div>
                ))}
              </Card>
            </div>
          </>
        )
      )}

      {/* Users tab */}
      {tab === 'users' && (
        uLoad ? <LoadingState /> : uErr ? <ErrorState message={uErr} /> : (
          <Card>
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-display text-base font-semibold text-slate">
                All Users ({users?.length ?? 0})
              </h3>
              <button onClick={rUsers} className="flex items-center gap-1 text-muted hover:text-coral text-sm transition-colors">
                <RefreshCw size={13} /> Refresh
              </button>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-slate-100">
                    {['ID','Username','Email','Full Name','Role','Status','Joined','Actions'].map(h => (
                      <th key={h} className="text-left py-2 px-3 text-xs font-medium text-muted uppercase tracking-wider">{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {users?.map(u => (
                    <tr key={u.id} className="border-b border-slate-50 hover:bg-cream/50 transition-colors">
                      <td className="py-3 px-3 font-mono text-xs text-muted">{u.id}</td>
                      <td className="py-3 px-3 font-medium text-slate">{u.username}</td>
                      <td className="py-3 px-3 text-muted text-xs">{u.email}</td>
                      <td className="py-3 px-3 text-muted">{u.full_name || '—'}</td>
                      <td className="py-3 px-3">
                        <Badge variant={ROLE_COLORS[u.role] || 'default'}>{u.role}</Badge>
                      </td>
                      <td className="py-3 px-3">
                        <Badge variant={u.is_active ? 'green' : 'red'}>{u.is_active ? 'Active' : 'Disabled'}</Badge>
                      </td>
                      <td className="py-3 px-3 text-xs text-muted">
                        {new Date(u.created_at).toLocaleDateString()}
                      </td>
                      <td className="py-3 px-3">
                        <div className="flex items-center gap-2">
                          <button onClick={() => toggleRole(u)}
                            className="text-xs text-blue-500 hover:text-blue-700 font-medium transition-colors">
                            {u.role === 'admin' ? '→user' : '→admin'}
                          </button>
                          <button onClick={() => toggleActive(u)}
                            className={`text-xs font-medium transition-colors ${u.is_active ? 'text-amber-500 hover:text-amber-700' : 'text-emerald-500 hover:text-emerald-700'}`}>
                            {u.is_active ? 'Disable' : 'Enable'}
                          </button>
                          <button onClick={() => deleteUser(u.id)}
                            className="text-muted hover:text-rose-500 transition-colors">
                            <Trash2 size={13} />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        )
      )}

      {/* Logs tab */}
      {tab === 'logs' && (
        lLoad ? <LoadingState /> : lErr ? <ErrorState message={lErr} /> : (
          <Card>
            <h3 className="font-display text-base font-semibold text-slate mb-4">Recent Prediction Logs</h3>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-slate-100">
                    {['ID','City','Room/Property Type','Bedrooms','Rating','Predicted Price','Time'].map(h => (
                      <th key={h} className="text-left py-2 px-3 text-xs font-medium text-muted uppercase tracking-wider">{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {logs?.map(l => (
                    <tr key={l.id} className="border-b border-slate-50 hover:bg-cream/50 transition-colors">
                      <td className="py-3 px-3 font-mono text-xs text-muted">{l.id}</td>
                      <td className="py-3 px-3 font-medium text-slate">{l.city}</td>
                      <td className="py-3 px-3 text-muted text-xs">{l.room_type}</td>
                      <td className="py-3 px-3 text-center">{l.bedrooms}</td>
                      <td className="py-3 px-3">{l.review_score}</td>
                      <td className="py-3 px-3 font-mono font-medium text-coral">${l.predicted_price?.toFixed(0)}</td>
                      <td className="py-3 px-3 text-xs text-muted">
                        {new Date(l.created_at).toLocaleString()}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        )
      )}
    </div>
  )
}
