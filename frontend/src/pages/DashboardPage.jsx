import { useEffect, useState } from 'react'
import { Area, AreaChart, Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { useSearchParams } from 'react-router-dom'
import { useAuth } from '../context/useAuth'
import MarketMap from '../components/MarketMap'
import { Badge, EmptyState, Card, Input, KpiCard, LoadingState, SectionTitle, Select, formatCurrency } from '../components/ui'
import { fetchDashboard, fetchMarketMap, fetchReferenceData } from '../utils/api'
import { DEFAULT_CITY, DEFAULT_COUNTRY, firstCityForCountry, getCityOptions, getCountryOptions } from '../utils/locations'

export default function DashboardPage() {
  const { token, user } = useAuth()
  const [searchParams, setSearchParams] = useSearchParams()
  const [referenceData, setReferenceData] = useState(null)
  const [countries, setCountries] = useState([])
  const [country, setCountry] = useState(() => searchParams.get('country') || DEFAULT_COUNTRY)
  const [city, setCity] = useState(() => searchParams.get('city') || DEFAULT_CITY)
  const [cityOptions, setCityOptions] = useState([])
  const [dashboard, setDashboard] = useState(null)
  const [mapCountry, setMapCountry] = useState(() => searchParams.get('country') || DEFAULT_COUNTRY)
  const [mapCity, setMapCity] = useState(() => searchParams.get('city') || DEFAULT_CITY)
  const [mapCityOptions, setMapCityOptions] = useState([])
  const [mapPoints, setMapPoints] = useState([])
  const [mapZone, setMapZone] = useState('all')
  const [mapLoading, setMapLoading] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    fetchReferenceData()
      .then((reference) => {
        setReferenceData(reference)
        setCountries(getCountryOptions(reference))
        setCityOptions(getCityOptions(country, reference))
        setMapCityOptions(getCityOptions(mapCountry, reference))
      })
      .catch(() => {})
  }, [])

  useEffect(() => {
    const nextCity = searchParams.get('city')
    const nextCountry = searchParams.get('country')
    if (nextCountry && nextCountry !== country) {
      setCountry(nextCountry)
      setCityOptions(getCityOptions(nextCountry, referenceData))
    }
    if (nextCity && nextCity !== city) {
      setCity(nextCity)
    }
  }, [searchParams, city, country, referenceData])

  useEffect(() => {
    setLoading(true)
    setError('')
    fetchDashboard(city, country)
      .then(setDashboard)
      .catch((err) => {
        setError(err?.response?.data?.detail || 'Unable to load the executive dashboard.')
      })
      .finally(() => setLoading(false))
  }, [city, country, token])

  useEffect(() => {
    if (!mapCity || !mapCountry) return
    setMapLoading(true)
    setMapZone('all')
    fetchMarketMap(mapCity, mapCountry)
      .then(setMapPoints)
      .catch(() => setMapPoints([]))
      .finally(() => setMapLoading(false))
  }, [mapCity, mapCountry])

  if (loading && !dashboard) return <LoadingState />

  const mapZoneOptions = [...new Set(mapPoints.map((point) => point.zone))].sort()
  const visibleMapPoints = mapZone === 'all'
    ? mapPoints
    : mapPoints.filter((point) => point.zone === mapZone)

  return (
    <div className="space-y-6 page-enter">
      <SectionTitle
        eyebrow="Executive overview"
        title={`Welcome back, ${user?.full_name || user?.username}`}
        description="Monitor market performance, pricing conditions, and demand movement from a single decision surface."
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
                setSearchParams({ country: nextCountry, city: nextCity })
              }}
            >
              {countries.map((item) => (
                <option key={item.value} value={item.value}>{item.label}</option>
              ))}
            </Select>
            <Input
              list="dashboard-city-options"
              value={city}
              onChange={(event) => {
                const nextCity = event.target.value
                setCity(nextCity)
                setSearchParams({ country, city: nextCity })
              }}
            />
            <datalist id="dashboard-city-options">
              {cityOptions.map((item) => (
                <option key={item.value} value={item.value} />
              ))}
            </datalist>
          </div>
        }
      />

      {error ? (
        <EmptyState title="Dashboard unavailable" description={error} />
      ) : null}

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {(dashboard?.kpis || []).map((item) => <KpiCard key={item.label} item={item} />)}
      </div>

      <div className="grid gap-6 xl:grid-cols-[1.1fr,0.9fr]">
        <Card>
          <p className="text-sm font-semibold text-slate-900">Price and revenue trend</p>
          <div className="mt-5 h-80">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={dashboard?.trend_series || []}>
                <defs>
                  <linearGradient id="priceFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#0891b2" stopOpacity={0.35} />
                    <stop offset="95%" stopColor="#0891b2" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="period" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip formatter={(value) => formatCurrency(value)} />
                <Area type="monotone" dataKey="price" stroke="#0891b2" fill="url(#priceFill)" strokeWidth={2.5} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card>
          <p className="text-sm font-semibold text-slate-900">Price distribution</p>
          <div className="mt-5 h-80">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={dashboard?.price_distribution || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="bucket" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#0f172a" radius={[10, 10, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      <div className="grid gap-6 xl:grid-cols-[1.1fr,0.9fr]">
        <div>
          <SectionTitle
            eyebrow="Geography"
            title="Market map"
            description="Switch country, market, and zone to inspect neighborhood-level revenue and competitiveness."
            actions={
              <div className="grid w-full gap-3 md:w-[680px] md:grid-cols-3">
                <Select
                  label="Country"
                  value={mapCountry}
                  onChange={(event) => {
                    const nextCountry = event.target.value
                    const nextCities = getCityOptions(nextCountry, referenceData)
                    const nextCity = nextCities[0]?.value || mapCity
                    setMapCountry(nextCountry)
                    setMapCity(nextCity)
                    setMapCityOptions(nextCities)
                  }}
                >
                  {countries.map((item) => (
                    <option key={item.value} value={item.value}>{item.label}</option>
                  ))}
                </Select>
                <Select
                  label="Market"
                  value={mapCity}
                  onChange={(event) => setMapCity(event.target.value)}
                >
                  {mapCityOptions.map((item) => (
                    <option key={`${item.country}-${item.value}`} value={item.value}>{item.label}</option>
                  ))}
                </Select>
                <Select
                  label="Zone"
                  value={mapZone}
                  onChange={(event) => setMapZone(event.target.value)}
                >
                  <option value="all">All zones</option>
                  {mapZoneOptions.map((zone) => (
                    <option key={zone} value={zone}>{zone}</option>
                  ))}
                </Select>
              </div>
            }
          />
          <div className="mt-4">
            {mapLoading ? <LoadingState label="Loading market map..." /> : <MarketMap points={visibleMapPoints} />}
          </div>
        </div>
        <Card>
          <p className="text-sm font-semibold text-slate-900">Top recommendations</p>
          <div className="mt-5 space-y-3">
            {(dashboard?.top_recommendations || []).map((item) => (
              <div key={item.title} className="rounded-2xl border border-slate-200 p-4">
                <div className="flex items-center justify-between gap-3">
                  <p className="font-semibold text-slate-900">{item.title}</p>
                  <Badge tone={item.impact === 'High' ? 'warning' : 'accent'}>{item.impact}</Badge>
                </div>
                <p className="mt-2 text-sm text-slate-500">{item.action}</p>
              </div>
            ))}
          </div>
        </Card>
      </div>

      <div className="grid gap-6 xl:grid-cols-[0.95fr,1.05fr]">
        <Card>
          <p className="text-sm font-semibold text-slate-900">Zone comparison</p>
          <div className="mt-4 space-y-3">
            {(dashboard?.zone_comparison || []).slice(0, 4).map((zone) => (
              <div key={zone.zone} className="flex items-center justify-between rounded-2xl border border-slate-200 px-4 py-3 text-sm">
                <div>
                  <p className="font-semibold text-slate-900">{zone.zone}</p>
                  <p className="text-slate-500">ROI score {zone.roi_score} | Demand {zone.demand_index}</p>
                </div>
                <p className="font-semibold text-slate-900">{formatCurrency(zone.avg_price)}</p>
              </div>
            ))}
          </div>
        </Card>

        <Card>
          <p className="text-sm font-semibold text-slate-900">Recent notifications</p>
          <div className="mt-4 space-y-3">
            {(dashboard?.notifications || []).length ? (
              dashboard.notifications.map((notification) => (
                <div key={notification.id} className="rounded-2xl border border-slate-200 p-4">
                  <div className="flex items-center justify-between gap-3">
                    <p className="font-semibold text-slate-900">{notification.title}</p>
                    <Badge tone={notification.severity === 'critical' ? 'danger' : notification.severity === 'warning' ? 'warning' : 'accent'}>
                      {notification.severity}
                    </Badge>
                  </div>
                  <p className="mt-2 text-sm text-slate-500">{notification.message}</p>
                </div>
              ))
            ) : (
              <p className="text-sm text-slate-500">No notifications yet. New predictions and property actions will appear here.</p>
            )}
          </div>
        </Card>
      </div>
    </div>
  )
}
