import { useEffect, useMemo, useState } from 'react'
import { ArrowUpRight, BriefcaseBusiness, LineChart, Radar } from 'lucide-react'
import { Card, EmptyState, Input, KpiCard, LoadingState, SectionTitle, Select, formatCurrency } from '../components/ui'
import MarketMap from '../components/MarketMap'
import { useAuth } from '../context/useAuth'
import { fetchDashboard, fetchPredictionHistory, fetchReferenceData, fetchZoneComparison } from '../utils/api'
import { DEFAULT_CITY, DEFAULT_COUNTRY, firstCityForCountry, getCityOptions, getCountryOptions } from '../utils/locations'

export default function InvestorPage() {
  const { token, user } = useAuth()
  const [referenceData, setReferenceData] = useState(null)
  const [countries, setCountries] = useState([])
  const [country, setCountry] = useState(DEFAULT_COUNTRY)
  const [city, setCity] = useState(DEFAULT_CITY)
  const [cityOptions, setCityOptions] = useState([])
  const [dashboard, setDashboard] = useState(null)
  const [history, setHistory] = useState([])
  const [zones, setZones] = useState([])
  const [loading, setLoading] = useState(true)
  const [historyLoading, setHistoryLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    setHistoryLoading(true)
    Promise.all([fetchReferenceData(), fetchPredictionHistory(token)])
      .then(([reference, historyRows]) => {
        setReferenceData(reference)
        setCountries(getCountryOptions(reference))
        setCityOptions(getCityOptions(DEFAULT_COUNTRY, reference))
        setHistory(historyRows)
      })
      .catch((err) => {
        setError(err?.response?.data?.detail || 'Unable to load investor activity.')
      })
      .finally(() => setHistoryLoading(false))
  }, [token])

  useEffect(() => {
    setLoading(true)
    setError('')
    Promise.all([fetchDashboard(city, country), fetchZoneComparison(city, country)])
      .then(([dashboardPayload, zonesPayload]) => {
        setDashboard(dashboardPayload)
        setZones(zonesPayload)
      })
      .catch((err) => {
        setError(err?.response?.data?.detail || 'Unable to load investor intelligence.')
      })
      .finally(() => setLoading(false))
  }, [city, country])

  const investorKpis = useMemo(() => {
    const topZone = zones[0]
    const avgRoi = zones.length
      ? zones.reduce((sum, zone) => sum + zone.roi_score, 0) / zones.length
      : 0
    const avgOccupancy = zones.length
      ? zones.reduce((sum, zone) => sum + zone.occupancy_rate, 0) / zones.length
      : 0
    return [
      {
        label: 'Best zone',
        value: topZone?.zone || 'No data',
        delta: 9.2,
        trend: 'up',
        helper: topZone ? `ROI ${topZone.roi_score}` : 'Select a city to rank opportunities',
        format: 'text',
      },
      {
        label: 'Average ROI',
        value: avgRoi.toFixed(2),
        delta: 4.8,
        trend: 'up',
        helper: 'Cross-zone return estimate',
        format: 'score',
      },
      {
        label: 'Avg occupancy',
        value: (avgOccupancy * 100).toFixed(1),
        delta: 2.6,
        trend: 'up',
        helper: 'Expected stabilized occupancy',
        format: 'percent',
      },
      {
        label: 'Tracked predictions',
        value: history.length,
        delta: 6.1,
        trend: 'up',
        helper: 'Recent model outputs in your workspace',
        format: 'count',
      },
    ]
  }, [history.length, zones])

  const highConvictionZones = zones.slice(0, 3)
  const latestPrediction = history[0]

  if (loading && !dashboard) return <LoadingState label="Loading investor intelligence..." />

  return (
    <div className="space-y-6 page-enter">
      <SectionTitle
        eyebrow="Investor lab"
        title="Compare markets like an acquisitions team"
        description="Assess zone-level yield potential, booking strength, and pricing momentum before capital allocation."
        actions={
          <div className="grid w-full gap-3 md:w-[520px] md:grid-cols-2">
            <Select
              value={country}
              onChange={(event) => {
                const nextCountry = event.target.value
                const nextCity = firstCityForCountry(nextCountry, referenceData) || city
                setCountry(nextCountry)
                setCity(nextCity)
                setCityOptions(getCityOptions(nextCountry, referenceData))
              }}
            >
              {countries.map((item) => (
                <option key={item.value} value={item.value}>{item.label}</option>
              ))}
            </Select>
            <Input
              list="investor-city-options"
              value={city}
              onChange={(event) => setCity(event.target.value)}
            />
            <datalist id="investor-city-options">
              {cityOptions.map((item) => (
                <option key={item.value} value={item.value} />
              ))}
            </datalist>
          </div>
        }
      />

      {error ? (
        <EmptyState title="Investor workspace unavailable" description={error} />
      ) : null}

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {investorKpis.map((item) => <KpiCard key={item.label} item={item} />)}
      </div>

      <div className="grid gap-6 xl:grid-cols-[0.95fr,1.05fr]">
        <Card>
          <div className="flex items-start gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-rose-50 text-rose-500">
              <BriefcaseBusiness className="h-5 w-5" />
            </div>
            <div>
              <p className="text-sm font-semibold text-slate-900">Acquisition brief</p>
              <p className="mt-1 text-sm text-slate-500">
                Focus on the zones where pricing power, occupancy, and demand stay aligned.
              </p>
            </div>
          </div>
          <div className="mt-5 space-y-3">
            {highConvictionZones.length ? highConvictionZones.map((zone, index) => (
              <div key={zone.zone} className="rounded-2xl border border-slate-200 p-4">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <p className="text-xs font-semibold uppercase tracking-[0.25em] text-slate-400">Priority {index + 1}</p>
                    <p className="mt-2 font-semibold text-slate-900">{zone.zone}</p>
                    <p className="mt-1 text-sm text-slate-500">
                      Demand {zone.demand_index} | Supply {zone.supply_index}
                    </p>
                  </div>
                  <div className="text-right">
                    <p className="font-semibold text-slate-900">{formatCurrency(zone.avg_price)}</p>
                    <p className="text-sm text-slate-500">Occupancy {(zone.occupancy_rate * 100).toFixed(0)}%</p>
                  </div>
                </div>
              </div>
            )) : (
              <p className="text-sm text-slate-500">No investment brief available for this city yet.</p>
            )}
          </div>
        </Card>

        <Card>
          <div className="flex items-start gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-slate-100 text-slate-900">
              <LineChart className="h-5 w-5" />
            </div>
            <div>
              <p className="text-sm font-semibold text-slate-900">Latest model signal</p>
              <p className="mt-1 text-sm text-slate-500">
                Use the freshest prediction to calibrate entry pricing assumptions.
              </p>
            </div>
          </div>
          {historyLoading ? (
            <LoadingState label="Loading prediction history..." />
          ) : latestPrediction ? (
            <div className="mt-5 grid gap-4 md:grid-cols-2">
              <div className="rounded-2xl border border-slate-200 p-4">
                <p className="text-xs font-semibold uppercase tracking-[0.25em] text-slate-400">Market</p>
                <p className="mt-2 text-xl font-semibold text-slate-900">{latestPrediction.city}</p>
                <p className="mt-1 text-sm text-slate-500">{latestPrediction.zone || 'Core zone'}</p>
              </div>
              <div className="rounded-2xl border border-slate-200 p-4">
                <p className="text-xs font-semibold uppercase tracking-[0.25em] text-slate-400">Predicted price</p>
                <p className="mt-2 text-xl font-semibold text-slate-900">{formatCurrency(latestPrediction.predicted_price)}</p>
                <p className="mt-1 text-sm text-slate-500">Score {latestPrediction.competitiveness_score}</p>
              </div>
              <div className="rounded-2xl border border-slate-200 p-4">
                <p className="text-xs font-semibold uppercase tracking-[0.25em] text-slate-400">Occupancy</p>
                <p className="mt-2 text-xl font-semibold text-slate-900">{(latestPrediction.occupancy_rate * 100).toFixed(1)}%</p>
                <p className="mt-1 text-sm text-slate-500">Recent workflow for {user?.role}</p>
              </div>
              <div className="rounded-2xl border border-slate-200 p-4">
                <p className="text-xs font-semibold uppercase tracking-[0.25em] text-slate-400">Revenue</p>
                <p className="mt-2 text-xl font-semibold text-slate-900">{formatCurrency(latestPrediction.revenue_estimate)}</p>
                <p className="mt-1 text-sm text-slate-500">Projected monthly revenue</p>
              </div>
            </div>
          ) : (
            <div className="mt-5 rounded-2xl border border-dashed border-slate-200 p-4 text-sm text-slate-500">
              No prediction history yet. Run pricing scenarios to build an investor trail.
            </div>
          )}
        </Card>
      </div>

      <div className="grid gap-6 xl:grid-cols-[1fr,1fr]">
        <Card>
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-emerald-50 text-emerald-700">
              <Radar className="h-5 w-5" />
            </div>
            <div>
              <p className="text-sm font-semibold text-slate-900">Top investment zones</p>
              <p className="text-sm text-slate-500">Ranked by return and market tension.</p>
            </div>
          </div>
          <div className="mt-4 space-y-3">
            {zones.map((zone) => (
              <div key={zone.zone} className="rounded-2xl border border-slate-200 p-4">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <p className="font-semibold text-slate-900">{zone.zone}</p>
                    <p className="text-sm text-slate-500">Demand {zone.demand_index} | Supply {zone.supply_index}</p>
                  </div>
                  <div className="text-right">
                    <p className="font-semibold text-slate-900">{formatCurrency(zone.avg_price)}</p>
                    <p className="text-sm text-slate-500">ROI {zone.roi_score}</p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </Card>
        <div>
          <SectionTitle eyebrow="Map view" title="Neighborhood opportunity map" description="Use the geographic layer to spot premium clusters and revenue hotspots." />
          <MarketMap points={dashboard?.market_map || []} />
        </div>
      </div>

      <Card>
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-slate-100 text-slate-900">
            <ArrowUpRight className="h-5 w-5" />
          </div>
          <div>
            <p className="text-sm font-semibold text-slate-900">Prediction history and market activity</p>
            <p className="text-sm text-slate-500">Review the latest pricing evidence before allocating capital.</p>
          </div>
        </div>
        <div className="mt-4 overflow-x-auto">
          <table className="min-w-full text-left text-sm">
            <thead className="text-slate-500">
              <tr>
                <th className="px-3 py-3 font-medium">City</th>
                <th className="px-3 py-3 font-medium">Zone</th>
                <th className="px-3 py-3 font-medium">Predicted price</th>
                <th className="px-3 py-3 font-medium">Occupancy</th>
                <th className="px-3 py-3 font-medium">Revenue</th>
                <th className="px-3 py-3 font-medium">Score</th>
              </tr>
            </thead>
            <tbody>
              {history.map((row) => (
                <tr key={row.id} className="border-t border-slate-200">
                  <td className="px-3 py-3">{row.city}</td>
                  <td className="px-3 py-3 text-slate-500">{row.zone || 'Core zone'}</td>
                  <td className="px-3 py-3">{formatCurrency(row.predicted_price)}</td>
                  <td className="px-3 py-3">{(row.occupancy_rate * 100).toFixed(1)}%</td>
                  <td className="px-3 py-3">{formatCurrency(row.revenue_estimate)}</td>
                  <td className="px-3 py-3">{row.competitiveness_score}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {!history.length ? (
            <div className="px-3 py-6 text-sm text-slate-500">No activity yet for this workspace.</div>
          ) : null}
        </div>
      </Card>
    </div>
  )
}
