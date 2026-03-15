import { useState } from 'react'
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
  CartesianGrid, Cell,
} from 'recharts'
import {
  Globe, DollarSign, Building2, Star, TrendingUp,
} from 'lucide-react'
import {
  KpiCard, Card, SectionTitle, LoadingState, ErrorState, Select,
} from '../components/ui'
import { useAsync } from '../hooks/useAsync'
import {
  fetchMarketOverview, fetchCityStats,
} from '../utils/api'

const CORAL_SHADES = [
  '#E8705A','#D45F48','#F2A896','#C45240','#EA8570',
  '#B8432E','#F7C4B8','#CC5F4A','#E07A62','#A83828',
]

const fmt = (n) =>
  n >= 1_000_000
    ? `$${(n / 1_000_000).toFixed(1)}M`
    : n >= 1_000
    ? `$${(n / 1_000).toFixed(0)}k`
    : `$${n}`

export default function OverviewPage() {
  const { data: overview, loading: ovLoad, error: ovErr } = useAsync(fetchMarketOverview)
  const { data: stats,    loading: stLoad, error: stErr } = useAsync(fetchCityStats)
  const [sortBy, setSortBy] = useState('avg_price')

  if (ovLoad || stLoad) return <LoadingState text="Loading market data…" />
  if (ovErr || stErr)   return <ErrorState message={ovErr || stErr} />

  const sorted = [...stats].sort((a, b) => b[sortBy] - a[sortBy])

  const kpis = [
    {
      label: 'Total Listings',
      value: overview.total_listings.toLocaleString(),
      icon: Building2,
      sub: `${overview.cities_covered} cities covered`,
      delay: '',
    },
    {
      label: 'Global Avg Price',
      value: `$${overview.avg_global_price}`,
      icon: DollarSign,
      sub: 'Per night (USD)',
      trend: 3.2,
      delay: 'delay-100',
    },
    {
      label: 'Most Expensive',
      value: overview.most_expensive_city,
      icon: TrendingUp,
      sub: 'Highest avg price',
      delay: 'delay-200',
    },
    {
      label: 'Most Competitive',
      value: overview.most_competitive_city,
      icon: Globe,
      sub: 'Highest listing count',
      delay: 'delay-300',
    },
  ]

  return (
    <div className="animate-fade-in">
      <SectionTitle sub="Real-time Airbnb market intelligence across 10 global cities">
        Market Overview
      </SectionTitle>

      {/* KPI Row */}
      <div className="grid grid-cols-2 xl:grid-cols-4 gap-4 mb-8">
        {kpis.map((k) => (
          <KpiCard key={k.label} {...k} />
        ))}
      </div>

      {/* City Bar Chart */}
      <Card className="mb-6">
        <div className="flex items-center justify-between mb-5">
          <h3 className="font-display text-lg font-semibold text-slate">
            City Price Comparison
          </h3>
          <Select
            value={sortBy}
            onChange={setSortBy}
            options={[
              { value: 'avg_price',      label: 'Avg Price' },
              { value: 'listing_count',  label: 'Listing Count' },
              { value: 'avg_review_score', label: 'Review Score' },
            ]}
          />
        </div>
        <ResponsiveContainer width="100%" height={300}>
          <BarChart data={sorted} margin={{ left: 10, right: 10, bottom: 20 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#F0F4F8" />
            <XAxis
              dataKey="city"
              tick={{ fontSize: 11, fill: '#718096' }}
              angle={-30}
              textAnchor="end"
              interval={0}
            />
            <YAxis
              tick={{ fontSize: 11, fill: '#718096' }}
              tickFormatter={(v) =>
                sortBy === 'avg_price' ? `$${v}` : v.toLocaleString()
              }
            />
            <Tooltip
              formatter={(v) =>
                sortBy === 'avg_price' ? [`$${v}`, 'Avg Price'] : [v.toLocaleString(), sortBy]
              }
            />
            <Bar dataKey={sortBy} radius={[6, 6, 0, 0]}>
              {sorted.map((_, i) => (
                <Cell key={i} fill={CORAL_SHADES[i % CORAL_SHADES.length]} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </Card>

      {/* City Stats Table */}
      <Card>
        <h3 className="font-display text-lg font-semibold text-slate mb-4">
          City Details
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-100">
                {['City','Currency','Avg Price','Min','Max','Listings','Avg Rating'].map(
                  (h) => (
                    <th
                      key={h}
                      className="text-left py-2 px-3 text-xs font-medium text-muted uppercase tracking-wider"
                    >
                      {h}
                    </th>
                  )
                )}
              </tr>
            </thead>
            <tbody>
              {sorted.map((s, i) => (
                <tr
                  key={s.city}
                  className="border-b border-slate-50 hover:bg-cream/50 transition-colors"
                >
                  <td className="py-3 px-3 font-medium text-slate">{s.city}</td>
                  <td className="py-3 px-3">
                    <span className="px-2 py-0.5 bg-coral/10 text-coral text-xs rounded-full font-mono">
                      {s.currency}
                    </span>
                  </td>
                  <td className="py-3 px-3 font-mono font-medium text-slate">
                    ${s.avg_price}
                  </td>
                  <td className="py-3 px-3 text-muted font-mono">${s.min_price}</td>
                  <td className="py-3 px-3 text-muted font-mono">${s.max_price}</td>
                  <td className="py-3 px-3 text-muted">
                    {s.listing_count.toLocaleString()}
                  </td>
                  <td className="py-3 px-3">
                    <span className="flex items-center gap-1">
                      <Star size={11} className="text-amber-400 fill-amber-400" />
                      <span className="font-medium text-slate">{s.avg_review_score}</span>
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  )
}
