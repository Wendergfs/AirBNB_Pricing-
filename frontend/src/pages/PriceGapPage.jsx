import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid,
  Tooltip, Legend, ResponsiveContainer, ReferenceLine,
} from 'recharts'
import { Card, SectionTitle, LoadingState, ErrorState, Badge, KpiCard } from '../components/ui'
import { useAsync } from '../hooks/useAsync'
import { fetchPriceGap } from '../utils/api'
import { BarChart3, TrendingDown, TrendingUp } from 'lucide-react'

export default function PriceGapPage() {
  const { data, loading, error } = useAsync(fetchPriceGap)

  if (loading) return <LoadingState text="Analysing price gaps…" />
  if (error)   return <ErrorState message={error} />

  const totalOver   = data.reduce((s, d) => s + d.overpriced_count, 0)
  const totalUnder  = data.reduce((s, d) => s + d.underpriced_count, 0)
  const avgGap      = (data.reduce((s, d) => s + Math.abs(d.gap_percentage), 0) / data.length).toFixed(1)

  return (
    <div className="animate-fade-in">
      <SectionTitle sub="Comparing actual host prices against AI-predicted optimal prices">
        Price Gap Analysis
      </SectionTitle>

      {/* KPIs */}
      <div className="grid grid-cols-3 gap-4 mb-8">
        <KpiCard label="Overpriced Listings" value={totalOver.toLocaleString()}
          icon={TrendingUp} sub="Priced above AI optimum" delay="" />
        <KpiCard label="Underpriced Listings" value={totalUnder.toLocaleString()}
          icon={TrendingDown} sub="Revenue left on the table" delay="delay-100" />
        <KpiCard label="Avg Price Gap" value={`${avgGap}%`}
          icon={BarChart3} sub="Across all cities" delay="delay-200" />
      </div>

      {/* Bar comparison */}
      <Card className="mb-6">
        <h3 className="font-display text-lg font-semibold text-slate mb-5">
          Actual vs AI Predicted Price
        </h3>
        <ResponsiveContainer width="100%" height={340}>
          <BarChart
            data={data}
            margin={{ left: 10, right: 10, bottom: 20 }}
            barCategoryGap="30%"
          >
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
              tickFormatter={(v) => `$${v}`}
            />
            <Tooltip
              formatter={(v, name) => [
                `$${v}`,
                name === 'avg_actual_price' ? 'Actual' : 'AI Predicted',
              ]}
            />
            <Legend
              formatter={(v) =>
                v === 'avg_actual_price' ? 'Actual Price' : 'AI Predicted'
              }
              wrapperStyle={{ fontSize: 12, paddingTop: 12 }}
            />
            <Bar dataKey="avg_actual_price"    fill="#2D3748" radius={[5, 5, 0, 0]} />
            <Bar dataKey="avg_predicted_price" fill="#E8705A" radius={[5, 5, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </Card>

      {/* Gap % chart */}
      <Card className="mb-6">
        <h3 className="font-display text-lg font-semibold text-slate mb-5">
          Price Gap % (Positive = Under-priced)
        </h3>
        <ResponsiveContainer width="100%" height={240}>
          <BarChart
            data={data}
            margin={{ left: 10, right: 10, bottom: 20 }}
          >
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
              tickFormatter={(v) => `${v}%`}
            />
            <Tooltip formatter={(v) => [`${v}%`, 'Gap']} />
            <ReferenceLine y={0} stroke="#2D3748" strokeWidth={1.5} />
            <Bar
              dataKey="gap_percentage"
              radius={[5, 5, 0, 0]}
              fill="#E8705A"
            />
          </BarChart>
        </ResponsiveContainer>
      </Card>

      {/* Table */}
      <Card>
        <h3 className="font-display text-lg font-semibold text-slate mb-4">
          City Breakdown
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-100">
                {['City','Actual Avg','AI Predicted','Gap %','Overpriced','Underpriced'].map(
                  (h) => (
                    <th key={h} className="text-left py-2 px-3 text-xs font-medium text-muted uppercase tracking-wider">
                      {h}
                    </th>
                  )
                )}
              </tr>
            </thead>
            <tbody>
              {data.map((d) => (
                <tr key={d.city} className="border-b border-slate-50 hover:bg-cream/50 transition-colors">
                  <td className="py-3 px-3 font-medium text-slate">{d.city}</td>
                  <td className="py-3 px-3 font-mono text-slate">${d.avg_actual_price}</td>
                  <td className="py-3 px-3 font-mono text-coral">${d.avg_predicted_price}</td>
                  <td className="py-3 px-3">
                    <Badge variant={d.gap_percentage > 0 ? 'green' : 'red'}>
                      {d.gap_percentage > 0 ? '+' : ''}{d.gap_percentage}%
                    </Badge>
                  </td>
                  <td className="py-3 px-3 text-muted">{d.overpriced_count.toLocaleString()}</td>
                  <td className="py-3 px-3 text-muted">{d.underpriced_count.toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  )
}
