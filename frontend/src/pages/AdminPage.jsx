import { useEffect, useMemo, useState } from 'react'
import { Activity, ShieldCheck, UserCog, Users } from 'lucide-react'
import { Badge, Button, Card, EmptyState, LoadingState, SectionTitle } from '../components/ui'
import { useAuth } from '../context/useAuth'
import { fetchAdminOverview, fetchAdminUsers, updateAdminUser } from '../utils/api'

function formatApiDetail(detail) {
  if (detail == null) return 'Request failed'
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail.map((item) => (typeof item === 'object' && item?.msg ? item.msg : JSON.stringify(item))).join(' · ')
  }
  if (typeof detail === 'object' && detail?.message) return String(detail.message)
  return 'Request failed'
}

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
      setError(formatApiDetail(err?.response?.data?.detail) || 'Unable to load the admin control plane.')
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

  if (loading && !overview) return <LoadingState label="Loading admin control plane..." />

  return (
    <div className="space-y-6 page-enter">
      <SectionTitle eyebrow="Admin control" title="Monitor growth, operations, and system health" description="This view consolidates platform usage, user management, and pricing engine telemetry." />

      {error ? (
        <EmptyState title="Admin workspace unavailable" description={error} />
      ) : null}

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {(overview?.kpis || []).map((item) => (
          <Card key={item.label}>
            <p className="text-xs font-semibold uppercase tracking-[0.3em] text-slate-500">{item.label}</p>
            <p className="mt-3 text-3xl font-semibold text-slate-950">{item.value}</p>
            <p className="mt-2 text-sm text-slate-500">{item.helper}</p>
          </Card>
        ))}
      </div>

      <div className="grid gap-6 xl:grid-cols-[0.95fr,1.05fr]">
        <Card>
          <div className="flex items-start gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-slate-100 text-slate-900">
              <Users className="h-5 w-5" />
            </div>
            <div>
              <p className="text-sm font-semibold text-slate-900">User mix</p>
              <p className="mt-1 text-sm text-slate-500">Track the platform balance across roles and account health.</p>
            </div>
          </div>
          <div className="mt-5 grid gap-3 md:grid-cols-2">
            {[
              { label: 'Admins', value: userMix.admins, icon: ShieldCheck },
              { label: 'Hosts', value: userMix.hosts, icon: UserCog },
              { label: 'Investors', value: userMix.investors, icon: Activity },
              { label: 'Disabled', value: userMix.disabled, icon: Users },
            ].map(({ label, value, icon: Icon }) => (
              <div key={label} className="rounded-2xl border border-slate-200 p-4">
                <div className="flex items-center gap-3">
                  <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-rose-50 text-rose-500">
                    <Icon className="h-4 w-4" />
                  </div>
                  <div>
                    <p className="text-sm text-slate-500">{label}</p>
                    <p className="text-xl font-semibold text-slate-900">{value}</p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </Card>

        <Card>
          <p className="text-sm font-semibold text-slate-900">Governance priorities</p>
          <div className="mt-4 space-y-3">
            <div className="rounded-2xl border border-slate-200 p-4">
              <p className="font-semibold text-slate-900">Access control</p>
              <p className="mt-1 text-sm text-slate-500">
                Expired sessions now clear local auth state and return the user to sign-in before further privileged calls.
              </p>
            </div>
            <div className="rounded-2xl border border-slate-200 p-4">
              <p className="font-semibold text-slate-900">Operator workflow</p>
              <p className="mt-1 text-sm text-slate-500">
                Use user actions below to activate, disable, or reassign accounts without opening raw database tools.
              </p>
            </div>
            <div className="rounded-2xl border border-slate-200 p-4">
              <p className="font-semibold text-slate-900">Telemetry review</p>
              <p className="mt-1 text-sm text-slate-500">
                Keep an eye on recent predictions and system metrics to catch drift and adoption issues early.
              </p>
            </div>
          </div>
        </Card>
      </div>

      <div className="grid gap-6 xl:grid-cols-[1fr,1fr]">
        <Card>
          <p className="text-sm font-semibold text-slate-900">System metrics</p>
          <div className="mt-4 space-y-3">
            {(overview?.system_metrics || []).map((metric) => (
              <div key={metric.name} className="flex items-center justify-between rounded-2xl border border-slate-200 px-4 py-3">
                <div>
                  <p className="font-semibold text-slate-900">{metric.name}</p>
                  <p className="text-sm text-slate-500">{metric.value}</p>
                </div>
                <Badge tone={metric.status === 'healthy' ? 'success' : 'warning'}>{metric.status}</Badge>
              </div>
            ))}
          </div>
        </Card>
        <Card>
          <p className="text-sm font-semibold text-slate-900">Recent prediction activity</p>
          <div className="mt-4 space-y-3">
            {(overview?.recent_predictions || []).map((row) => (
              <div key={row.id} className="rounded-2xl border border-slate-200 p-4">
                <p className="font-semibold text-slate-900">{row.city} | {row.zone || 'Core zone'}</p>
                <p className="mt-1 text-sm text-slate-500">
                  Price {row.predicted_price} | Occupancy {(row.occupancy_rate * 100).toFixed(1)}% | Score {row.competitiveness_score}
                </p>
              </div>
            ))}
          </div>
        </Card>
      </div>

      <Card>
        <p className="text-sm font-semibold text-slate-900">User management</p>
        {userActionError ? (
          <p className="mt-3 rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">{userActionError}</p>
        ) : null}
        <div className="mt-4 overflow-x-auto">
          <table className="min-w-full text-left text-sm">
            <thead className="text-slate-500">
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
                <tr key={user.id} className="border-t border-slate-200">
                  <td className="px-3 py-3">
                    <p className="font-semibold text-slate-900">{user.full_name || user.username}</p>
                    <p className="text-slate-500">{user.email}</p>
                  </td>
                  <td className="px-3 py-3 capitalize">{user.role}</td>
                  <td className="px-3 py-3">
                    <Badge tone={user.is_active ? 'success' : 'danger'}>{user.is_active ? 'active' : 'disabled'}</Badge>
                  </td>
                  <td className="px-3 py-3">
                    {isSelf ? (
                      <p className="text-sm text-slate-500">Signed-in account — use another admin to change this row.</p>
                    ) : (
                    <div className="flex flex-wrap gap-2">
                      {showSetInvestor ? (
                        <Button type="button" tone="secondary" onClick={() => promoteToInvestor(user.id)} disabled={busy}>
                          {busy ? 'Updating...' : 'Set investor'}
                        </Button>
                      ) : null}
                      {showSetHost ? (
                        <Button type="button" tone="secondary" onClick={() => promoteToHost(user.id)} disabled={busy}>
                          {busy ? 'Updating...' : 'Set host'}
                        </Button>
                      ) : null}
                      <Button type="button" tone="secondary" onClick={() => toggleUser(user)} disabled={busy}>
                        {busy ? 'Updating...' : (user.is_active ? 'Disable' : 'Enable')}
                      </Button>
                    </div>
                    )}
                  </td>
                </tr>
              )})}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  )
}
