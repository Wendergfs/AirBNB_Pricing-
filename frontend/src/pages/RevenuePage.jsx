import { useState } from 'react'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, Cell,
} from 'recharts'
import {
  Card, SectionTitle, LoadingState, ErrorState,
  RangeSlider, KpiCard,
} from '../components/ui'
import { useAsync } from '../hooks/useAsync'
import { fetchRevenueProjections } from '../utils/api'
import { DollarSign, TrendingUp, Building2 } from 'lucide-react'

const CORAL_SHADES = [
  '#E8705A','#D45F48','#F2A896','#C45240','#EA8570',
  '#B8432E','#F7C4B8','#CC5F4A','#E07A62','#A83828',
]

export default function RevenuePage() {
  const [occupancy, setOccupancy] = useState(0.70)

  const { data, loading, error, refetch } = useAsync(
    () => fetchRevenueProjections(occupancy),
    [occupancy]
  )

  if (loading) return <LoadingState text="Calculating revenue projections…" />
  if (error)   return <ErrorState message={error} />

  const sorted = [...data].sort((a, b) => b.projected_annual_revenue - a.projected_annual_revenue)
  const totalAnnual = data.reduce((s, d) => s + d.projected_annual_revenue, 0)
  const bestCity    = sorted[0]
  const avgMonthly  = (data.reduce((s, d) => s + d.projected_monthly_revenue, 0) / data.length).toFixed(0)

  return (
    <div className="animate-fade-in">
      <SectionTitle sub="Forecast annual and monthly revenue by city based on occupancy rate">
        Revenue Projections
      </SectionTitle>

      {/* Slider */}
      <Card className="mb-6">
        <RangeSlider
          label="Occupancy Rate"
          value={occupancy}
          onChange={setOccupancy}
          min={0.1}
          max={1.0}
          step={0.01}
          format={(v) => `${(v * 100).toFixed(0)}%`}
        />
        <p className="text-xs text-muted mt-2">
          Drag the slider to see how occupancy rate affects revenue projections.
        </p>
      </Card>

      {/* KPIs */}
      <div className="grid grid-cols-3 gap-4 mb-8">
        <KpiCard
          label="Best City"
          value={bestCity.city}
          icon={TrendingUp}
          sub={`$${bestCity.projected_annual_revenue.toLocaleString()}/yr`}
        />
        <KpiCard
          label="Global Avg Monthly"
          value={`$${Number(avgMonthly).toLocaleString()}`}
          icon={DollarSign}
          sub="Per listing average"
          delay="delay-100"
        />
        <KpiCard
          label="Portfolio Total"
          value={`$${(totalAnnual / 1_000_000).toFixed(1)}M`}
          icon={Building2}
          sub="Combined annual revenue"
          delay="delay-200"
        />
      </div>

      {/* Annual revenue bar */}
      <Card className="mb-6">
        <h3 className="font-display text-lg font-semibold text-slate mb-5">
          Projected Annual Revenue by City
        </h3>
        <ResponsiveContainer width="100%" height={320}>
          <BarChart data={sorted} margin={{ left: 20, right: 10, bottom: 20 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#F0F4F8" />
            <XAxis
              dataKey="city"
              tick={{ fontSize: 10, fill: '#718096' }}
              angle={-25}
              textAnchor="end"
              interval={0}
            />
            <YAxis
              tick={{ fontSize: 11, fill: '#718096' }}
              tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`}
            />
            <Tooltip
              formatter={(v) => [`$${v.toLocaleString()}`, 'Annual Revenue']}
            />
            <Bar dataKey="projected_annual_revenue" radius={[6, 6, 0, 0]}>
              {sorted.map((_, i) => (
                <Cell key={i} fill={CORAL_SHADES[i % CORAL_SHADES.length]} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </Card>

      {/* Detailed Table */}
      <Card>
        <h3 className="font-display text-lg font-semibold text-slate mb-4">
          Detailed Projections
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-100">
                {['City','Avg Nightly','Occupancy','Monthly Revenue','Annual Revenue'].map(
                  (h) => (
                    <th key={h} className="text-left py-2 px-3 text-xs font-medium text-muted uppercase tracking-wider">
                      {h}
                    </th>
                  )
                )}
              </tr>
            </thead>
            <tbody>
              {sorted.map((d) => (
                <tr key={d.city} className="border-b border-slate-50 hover:bg-cream/50 transition-colors">
                  <td className="py-3 px-3 font-medium text-slate">{d.city}</td>
                  <td className="py-3 px-3 font-mono text-slate">${d.avg_nightly_price.toFixed(0)}</td>
                  <td className="py-3 px-3">
                    <div className="flex items-center gap-2">
                      <div className="flex-1 h-1.5 bg-slate-100 rounded-full overflow-hidden">
                        <div
                          className="h-full bg-coral rounded-full"
                          style={{ width: `${d.occupancy_rate * 100}%` }}
                        />
                      </div>
                      <span className="text-xs font-mono text-muted w-8">
                        {(d.occupancy_rate * 100).toFixed(0)}%
                      </span>
                    </div>
                  </td>
                  <td className="py-3 px-3 font-mono text-slate">
                    ${d.projected_monthly_revenue.toLocaleString()}
                  </td>
                  <td className="py-3 px-3 font-mono font-semibold text-coral">
                    ${d.projected_annual_revenue.toLocaleString()}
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
