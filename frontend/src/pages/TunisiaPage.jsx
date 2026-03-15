import { useState } from 'react'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, Cell, RadarChart, Radar, PolarGrid,
  PolarAngleAxis, LineChart, Line, Legend,
} from 'recharts'
import {
  Card, SectionTitle, LoadingState, ErrorState,
  Badge, KpiCard, Select, Spinner,
} from '../components/ui'
import { useAsync } from '../hooks/useAsync'
import axios from 'axios'
import { clsx } from 'clsx'
import { Sparkles, TrendingUp, DollarSign, Star, MapPin, ChevronRight } from 'lucide-react'

const fetchOverview     = () => axios.get('/api/v1/tunisia/market-overview').then(r => r.data)
const fetchSeasons      = () => axios.get('/api/v1/tunisia/season-analysis').then(r => r.data)
const fetchAmenities    = () => axios.get('/api/v1/tunisia/amenity-impact').then(r => r.data)

const TN_CITIES = [
  'Ariana','Bizerte','Djerba','Gabes','Hammamet',
  'Kelibia','La Marsa','Mahdia','Monastir','Nabeul','Sfax','Sousse','Tunis',
]
const PROP_TYPES = ['Apartment','Loft','Penthouse','Studio','Villa']
const SEASONS    = ['High','Medium','Low']
const AMENITIES  = [
  'Air Conditioning','Balcony','Heating','Kitchen',
  'Parking','Pool','Sea View','Security','Washer','Wifi',
]

const CORAL_SHADES = ['#D85A30','#E8705A','#F2A896','#B84D27','#EA8570','#C45240','#F5C4B3','#993C1D','#E07A62','#A83828','#F7D4C8','#7A2E12','#CC5340']
const SEASON_COLOR = { High: '#D85A30', Medium: '#D69E2E', Low: '#3182CE' }

function FieldSelect({ label, value, onChange, options }) {
  return (
    <div className="flex flex-col gap-1.5">
      {label && <label className="text-xs font-medium text-muted uppercase tracking-wider">{label}</label>}
      <select value={value} onChange={e => onChange(e.target.value)}
        className="border border-slate-200 rounded-lg px-3 py-2.5 text-sm text-slate bg-white
                   focus:outline-none focus:ring-2 focus:ring-coral/30 focus:border-coral transition-colors">
        {options.map(o => <option key={o.value ?? o} value={o.value ?? o}>{o.label ?? o}</option>)}
      </select>
    </div>
  )
}

function AmenityCheckbox({ label, checked, onChange }) {
  return (
    <label className={clsx(
      'flex items-center gap-2 px-3 py-2 rounded-lg cursor-pointer text-sm border transition-all',
      checked ? 'border-coral bg-coral/10 text-coral' : 'border-slate-200 text-muted hover:border-slate-300'
    )}>
      <input type="checkbox" checked={checked} onChange={e => onChange(e.target.checked)} className="hidden" />
      <span className={clsx('w-3.5 h-3.5 rounded border-2 flex items-center justify-center flex-shrink-0',
        checked ? 'border-coral bg-coral' : 'border-slate-300'
      )}>
        {checked && <span className="text-white text-xs font-bold leading-none">✓</span>}
      </span>
      {label}
    </label>
  )
}

export default function TunisiaPage() {
  const { data: overview,  loading: ovLoad,  error: ovErr  } = useAsync(fetchOverview)
  const { data: seasons,   loading: seLoad,  error: seErr  } = useAsync(fetchSeasons)
  const { data: amenities, loading: amLoad,  error: amErr  } = useAsync(fetchAmenities)

  const [tab, setTab] = useState('overview')

  // Predictor state
  const [form, setForm] = useState({
    city: 'Tunis', property_type: 'Apartment', season: 'Medium',
    rooms: 2, rating: 4.2, reviews: 30, occupancy_rate: 0.54,
    amenities: [],
  })
  const [result,  setResult]  = useState(null)
  const [predLoading, setPredLoading] = useState(false)
  const [predError,   setPredError]   = useState(null)

  const set = k => v => setForm(f => ({ ...f, [k]: v }))
  const toggleAm = am => setForm(f => ({
    ...f,
    amenities: f.amenities.includes(am)
      ? f.amenities.filter(a => a !== am)
      : [...f.amenities, am],
  }))

  async function runPredict() {
    setPredLoading(true); setPredError(null)
    try {
      const res = await axios.post('/api/v1/tunisia/predict', {
        ...form,
        rooms: Number(form.rooms),
        rating: Number(form.rating),
        reviews: Number(form.reviews),
        occupancy_rate: Number(form.occupancy_rate),
      })
      setResult(res.data)
    } catch (e) {
      setPredError(e?.response?.data?.detail || e.message)
    } finally {
      setPredLoading(false)
    }
  }

  const TABS = [
    { id: 'overview', label: 'Market Overview' },
    { id: 'predict',  label: 'Price Predictor' },
    { id: 'seasons',  label: 'Seasonal Analysis' },
    { id: 'amenities',label: 'Amenity Impact' },
  ]

  return (
    <div className="animate-fade-in">
      {/* Header */}
      <div className="flex items-center gap-3 mb-2">
        <div className="w-9 h-9 rounded-xl bg-coral/10 flex items-center justify-center flex-shrink-0">
          <MapPin size={18} className="text-coral" />
        </div>
        <div>
          <h1 className="font-display text-2xl font-semibold text-slate">Tunisia Market</h1>
          <p className="text-sm text-muted">13 cities · 10,000 listings · Prices in TND</p>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex gap-1 my-5 bg-cream rounded-xl p-1 w-fit flex-wrap">
        {TABS.map(({ id, label }) => (
          <button key={id} onClick={() => setTab(id)}
            className={`px-4 py-2 text-sm font-medium rounded-lg transition-all ${
              tab === id ? 'bg-white text-coral shadow-sm' : 'text-muted hover:text-slate'
            }`}>
            {label}
          </button>
        ))}
      </div>

      {/* ── OVERVIEW ─────────────────────────────────────────────────── */}
      {tab === 'overview' && (
        ovLoad ? <LoadingState text="Loading Tunisia market data…" /> :
        ovErr  ? <ErrorState message={ovErr} /> : overview && (
          <>
            <div className="grid grid-cols-2 xl:grid-cols-4 gap-4 mb-6">
              <KpiCard label="Total Listings" value={overview.total_listings?.toLocaleString()}
                icon={TrendingUp} sub={`${overview.cities_covered} cities`} />
              <KpiCard label="Avg Price (TND)" value={`${overview.avg_national_price_tnd} TND`}
                icon={DollarSign} sub="≈ $69 USD" delay="delay-100" />
              <KpiCard label="Most Expensive" value={overview.most_expensive_city}
                icon={Star} sub="Highest avg price" delay="delay-200" />
              <KpiCard label="Best Revenue" value={overview.highest_revenue_city}
                icon={TrendingUp} sub="Highest monthly rev." delay="delay-300" />
            </div>

            {/* City bar chart */}
            <Card className="mb-5">
              <h3 className="font-display text-lg font-semibold text-slate mb-4">
                Average Nightly Price by City (TND)
              </h3>
              <ResponsiveContainer width="100%" height={260}>
                <BarChart data={[...overview.city_stats].sort((a,b) => b.avg_price - a.avg_price)}
                  margin={{ left: 10, right: 10, bottom: 20 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#F0F4F8" />
                  <XAxis dataKey="city" tick={{ fontSize: 10, fill: '#718096' }} angle={-30} textAnchor="end" interval={0} />
                  <YAxis tick={{ fontSize: 11, fill: '#718096' }} tickFormatter={v => `${v} TND`} />
                  <Tooltip formatter={v => [`${v} TND`, 'Avg Price']} />
                  <Bar dataKey="avg_price" radius={[5,5,0,0]}>
                    {overview.city_stats.map((_, i) => <Cell key={i} fill={CORAL_SHADES[i % CORAL_SHADES.length]} />)}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </Card>

            {/* Stats table */}
            <Card>
              <h3 className="font-display text-base font-semibold text-slate mb-3">City Details</h3>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-slate-100">
                      {['City','Avg Price (TND)','Min','Max','Listings','Avg Rating','Occupancy','Monthly Rev.'].map(h => (
                        <th key={h} className="text-left py-2 px-3 text-xs font-medium text-muted uppercase tracking-wider">{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {[...overview.city_stats].sort((a,b) => b.avg_price - a.avg_price).map(s => (
                      <tr key={s.city} className="border-b border-slate-50 hover:bg-cream/50 transition-colors">
                        <td className="py-2.5 px-3 font-medium text-slate">{s.city}</td>
                        <td className="py-2.5 px-3 font-mono text-coral font-medium">{s.avg_price}</td>
                        <td className="py-2.5 px-3 text-muted font-mono">{s.min_price}</td>
                        <td className="py-2.5 px-3 text-muted font-mono">{s.max_price}</td>
                        <td className="py-2.5 px-3 text-muted">{s.listing_count?.toLocaleString()}</td>
                        <td className="py-2.5 px-3">⭐ {s.avg_rating}</td>
                        <td className="py-2.5 px-3">
                          <div className="flex items-center gap-2">
                            <div className="w-16 h-1.5 bg-slate-100 rounded-full overflow-hidden">
                              <div className="h-full bg-coral rounded-full" style={{ width: `${Math.round(s.avg_occupancy * 100)}%` }} />
                            </div>
                            <span className="text-xs text-muted font-mono">{Math.round(s.avg_occupancy * 100)}%</span>
                          </div>
                        </td>
                        <td className="py-2.5 px-3 font-mono font-medium text-slate">{s.avg_monthly_revenue?.toLocaleString()} TND</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          </>
        )
      )}

      {/* ── PREDICTOR ────────────────────────────────────────────────── */}
      {tab === 'predict' && (
        <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">
          <Card className="lg:col-span-3">
            <h3 className="font-display text-lg font-semibold text-slate mb-4">Listing Details</h3>
            <div className="grid grid-cols-2 gap-4 mb-4">
              <FieldSelect label="City" value={form.city} onChange={set('city')} options={TN_CITIES} />
              <FieldSelect label="Property Type" value={form.property_type} onChange={set('property_type')} options={PROP_TYPES} />
              <FieldSelect label="Season" value={form.season} onChange={set('season')} options={SEASONS} />
              <div className="flex flex-col gap-1.5">
                <label className="text-xs font-medium text-muted uppercase tracking-wider">Rooms</label>
                <input type="number" min={1} max={10} value={form.rooms}
                  onChange={e => set('rooms')(e.target.value)}
                  className="border border-slate-200 rounded-lg px-3 py-2.5 text-sm text-slate bg-white
                             focus:outline-none focus:ring-2 focus:ring-coral/30 focus:border-coral transition-colors" />
              </div>
              <div className="flex flex-col gap-1.5">
                <label className="text-xs font-medium text-muted uppercase tracking-wider">Rating (0–5)</label>
                <input type="number" min={0} max={5} step={0.1} value={form.rating}
                  onChange={e => set('rating')(e.target.value)}
                  className="border border-slate-200 rounded-lg px-3 py-2.5 text-sm text-slate bg-white
                             focus:outline-none focus:ring-2 focus:ring-coral/30 focus:border-coral transition-colors" />
              </div>
              <div className="flex flex-col gap-1.5">
                <label className="text-xs font-medium text-muted uppercase tracking-wider">Occupancy Rate</label>
                <input type="number" min={0} max={1} step={0.01} value={form.occupancy_rate}
                  onChange={e => set('occupancy_rate')(e.target.value)}
                  className="border border-slate-200 rounded-lg px-3 py-2.5 text-sm text-slate bg-white
                             focus:outline-none focus:ring-2 focus:ring-coral/30 focus:border-coral transition-colors" />
              </div>
            </div>

            <div className="mb-4">
              <p className="text-xs font-medium text-muted uppercase tracking-wider mb-2">Amenities</p>
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                {AMENITIES.map(am => (
                  <AmenityCheckbox key={am} label={am}
                    checked={form.amenities.includes(am)}
                    onChange={checked => toggleAm(am)} />
                ))}
              </div>
            </div>

            <button onClick={runPredict} disabled={predLoading}
              className="w-full flex items-center justify-center gap-2 bg-coral text-white
                         font-medium py-3 rounded-xl hover:bg-coral-dark active:scale-[0.98]
                         transition-all shadow-glow disabled:opacity-60">
              {predLoading
                ? <><Spinner size={16} className="text-white" />Predicting…</>
                : <><Sparkles size={16} />Predict Price<ChevronRight size={16} /></>}
            </button>
            {predError && <div className="mt-3 text-sm text-rose-600 bg-rose-50 rounded-lg px-3 py-2">{predError}</div>}
          </Card>

          <div className="lg:col-span-2 flex flex-col gap-4">
            {result ? (
              <>
                <Card className="border-coral/20 bg-gradient-to-br from-white to-coral/5 animate-fade-up">
                  <p className="text-xs font-medium text-muted uppercase tracking-wider mb-3">Recommended Price</p>
                  <p className="font-display text-5xl font-bold text-coral mb-1">
                    {result.predicted_price_tnd.toFixed(0)}
                    <span className="text-lg font-normal text-muted ml-1">TND/night</span>
                  </p>
                  <p className="text-sm text-muted">≈ <span className="font-mono font-medium text-slate">${result.predicted_price_usd.toFixed(0)} USD</span></p>
                  <div className="mt-4 pt-4 border-t border-slate-100 text-sm">
                    <div className="flex justify-between">
                      <span className="text-muted">Confidence range</span>
                      <span className="font-mono text-slate">
                        {result.confidence_interval.low.toFixed(0)} – {result.confidence_interval.high.toFixed(0)} TND
                      </span>
                    </div>
                  </div>
                </Card>

                <Card className="animate-fade-up delay-100">
                  <p className="text-xs font-medium text-muted uppercase tracking-wider mb-3">Market Position</p>
                  <span className={clsx('inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-sm font-medium',
                    result.market_position === 'below_market' ? 'bg-emerald-100 text-emerald-700' :
                    result.market_position === 'above_market' ? 'bg-rose-100 text-rose-700' :
                    'bg-amber-100 text-amber-700'
                  )}>
                    {result.market_position === 'below_market' ? '↓ Below Market' :
                     result.market_position === 'above_market' ? '↑ Above Market' : '● At Market'}
                  </span>
                  <p className="text-xs text-muted mt-2">Market avg: <strong className="text-slate">{result.market_avg_tnd.toFixed(0)} TND/night</strong></p>
                </Card>

                <Card className="animate-fade-up delay-200">
                  <p className="text-xs font-medium text-muted uppercase tracking-wider mb-3">Revenue Estimate</p>
                  <p className="font-display text-2xl font-bold text-slate">
                    {result.estimated_monthly_revenue_tnd.toLocaleString()} <span className="text-sm font-normal text-muted">TND/month</span>
                  </p>
                  <div className="mt-3 grid grid-cols-2 gap-2 text-xs">
                    {[['City', result.city],['Property', result.property_type],['Season', result.season],['Currency', result.currency]].map(([k,v]) => (
                      <div key={k}><span className="text-muted">{k}: </span><strong className="text-slate">{v}</strong></div>
                    ))}
                  </div>
                </Card>
              </>
            ) : (
              <Card className="flex flex-col items-center justify-center py-16 text-center border-dashed">
                <div className="w-14 h-14 rounded-2xl bg-coral/10 flex items-center justify-center mb-3">
                  <Sparkles size={24} className="text-coral" />
                </div>
                <p className="font-medium text-slate mb-1">No prediction yet</p>
                <p className="text-sm text-muted">Configure your listing and click Predict Price</p>
              </Card>
            )}
          </div>
        </div>
      )}

      {/* ── SEASONS ──────────────────────────────────────────────────── */}
      {tab === 'seasons' && (
        seLoad ? <LoadingState text="Loading seasonal data…" /> :
        seErr  ? <ErrorState message={seErr} /> : seasons && (
          <>
            <div className="grid grid-cols-3 gap-4 mb-6">
              {seasons.map(s => (
                <Card key={s.season} className={clsx('border-l-4', {
                  'border-l-rose-400': s.season === 'High',
                  'border-l-amber-400': s.season === 'Medium',
                  'border-l-blue-400': s.season === 'Low',
                })}>
                  <div className="flex items-center justify-between mb-2">
                    <p className="font-medium text-slate">{s.season} Season</p>
                    <span className={clsx('px-2 py-0.5 rounded-full text-xs font-medium', {
                      'bg-rose-100 text-rose-700': s.season === 'High',
                      'bg-amber-100 text-amber-700': s.season === 'Medium',
                      'bg-blue-100 text-blue-700': s.season === 'Low',
                    })}>{s.count?.toLocaleString()} listings</span>
                  </div>
                  <p className="font-display text-2xl font-bold text-slate">{s.avg_price?.toFixed(0)} <span className="text-sm font-normal text-muted">TND</span></p>
                  <div className="mt-2 text-xs text-muted space-y-1">
                    <div className="flex justify-between"><span>Avg Occupancy</span><strong className="text-slate">{Math.round(s.avg_occupancy * 100)}%</strong></div>
                    <div className="flex justify-between"><span>Avg Revenue</span><strong className="text-slate">{s.avg_revenue?.toFixed(0)} TND</strong></div>
                  </div>
                </Card>
              ))}
            </div>

            <Card>
              <h3 className="font-display text-lg font-semibold text-slate mb-4">Season Comparison</h3>
              <div className="legend-row flex gap-4 mb-3 text-xs text-muted">
                {seasons.map(s => (
                  <span key={s.season} className="flex items-center gap-1">
                    <span className="w-3 h-3 rounded-sm" style={{ background: SEASON_COLOR[s.season] }} />
                    {s.season}
                  </span>
                ))}
              </div>
              <ResponsiveContainer width="100%" height={240}>
                <BarChart data={seasons} margin={{ left: 10 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#F0F4F8" />
                  <XAxis dataKey="season" tick={{ fontSize: 12, fill: '#718096' }} />
                  <YAxis tick={{ fontSize: 11, fill: '#718096' }} tickFormatter={v => `${v} TND`} />
                  <Tooltip formatter={v => [`${v} TND`, 'Avg Price']} />
                  <Bar dataKey="avg_price" radius={[6,6,0,0]}>
                    {seasons.map(s => <Cell key={s.season} fill={SEASON_COLOR[s.season]} />)}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </Card>
          </>
        )
      )}

      {/* ── AMENITIES ────────────────────────────────────────────────── */}
      {tab === 'amenities' && (
        amLoad ? <LoadingState text="Analysing amenity impact…" /> :
        amErr  ? <ErrorState message={amErr} /> : amenities && (
          <>
            <Card className="mb-5">
              <h3 className="font-display text-lg font-semibold text-slate mb-4">Price Premium by Amenity (%)</h3>
              <ResponsiveContainer width="100%" height={280}>
                <BarChart data={amenities} layout="vertical" margin={{ left: 100, right: 40 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#F0F4F8" horizontal={false} />
                  <XAxis type="number" tick={{ fontSize: 11, fill: '#718096' }} tickFormatter={v => `${v}%`} />
                  <YAxis type="category" dataKey="amenity" tick={{ fontSize: 11, fill: '#2D3748' }} width={95} />
                  <Tooltip formatter={v => [`${v}%`, 'Price Premium']} />
                  <Bar dataKey="price_premium_pct" radius={[0,5,5,0]}>
                    {amenities.map((a, i) => (
                      <Cell key={i} fill={a.price_premium_pct > 5 ? '#D85A30' : a.price_premium_pct > 2 ? '#E8705A' : '#F2A896'} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </Card>

            <Card>
              <h3 className="font-display text-base font-semibold text-slate mb-3">Detailed Amenity Analysis</h3>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-slate-100">
                      {['Amenity','With Amenity','Without Amenity','Premium %','Listings'].map(h => (
                        <th key={h} className="text-left py-2 px-3 text-xs font-medium text-muted uppercase tracking-wider">{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {amenities.map(a => (
                      <tr key={a.amenity} className="border-b border-slate-50 hover:bg-cream/50 transition-colors">
                        <td className="py-2.5 px-3 font-medium text-slate">{a.amenity}</td>
                        <td className="py-2.5 px-3 font-mono text-coral">{a.avg_price_with} TND</td>
                        <td className="py-2.5 px-3 font-mono text-muted">{a.avg_price_without} TND</td>
                        <td className="py-2.5 px-3">
                          <Badge variant={a.price_premium_pct >= 8 ? 'coral' : a.price_premium_pct >= 4 ? 'amber' : 'default'}>
                            +{a.price_premium_pct}%
                          </Badge>
                        </td>
                        <td className="py-2.5 px-3 text-muted">{a.listing_count?.toLocaleString()}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          </>
        )
      )}
    </div>
  )
}
