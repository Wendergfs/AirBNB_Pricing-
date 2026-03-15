import { useState } from 'react'
import {
  RadarChart, Radar, PolarGrid, PolarAngleAxis,
  ResponsiveContainer, Tooltip, BarChart, Bar,
  XAxis, YAxis, CartesianGrid, Cell,
} from 'recharts'
import {
  Card, SectionTitle, LoadingState, ErrorState, Select, Badge,
} from '../components/ui'
import { useAsync } from '../hooks/useAsync'
import { fetchNeighbourhoods } from '../utils/api'
import { MapPin } from 'lucide-react'

const CITIES = [
  'New York','London','Paris','Amsterdam','Barcelona',
  'Berlin','Tokyo','Sydney','Toronto','Los Angeles',
]

const CORAL_SHADES = [
  '#E8705A','#D45F48','#F2A896','#C45240','#EA8570',
]

export default function GeographicPage() {
  const [city, setCity] = useState('Paris')

  const { data, loading, error } = useAsync(
    () => fetchNeighbourhoods(city),
    [city]
  )

  if (loading) return <LoadingState text="Loading neighbourhood data…" />
  if (error)   return <ErrorState message={error} />

  const sorted = [...data].sort((a, b) => b.avg_price - a.avg_price)
  const maxPrice = Math.max(...data.map((d) => d.avg_price))

  return (
    <div className="animate-fade-in">
      <SectionTitle sub="Neighbourhood-level price distribution and geographic hot spots">
        Geographic Price Distribution
      </SectionTitle>

      {/* City picker */}
      <div className="flex items-center gap-4 mb-6">
        <Select
          label="Select City"
          value={city}
          onChange={setCity}
          options={CITIES}
        />
        <div className="flex items-center gap-2 mt-5 text-sm text-muted">
          <MapPin size={14} className="text-coral" />
          {data.length} neighbourhoods analysed
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        {/* Horizontal bar chart */}
        <Card>
          <h3 className="font-display text-lg font-semibold text-slate mb-5">
            Average Price by Neighbourhood
          </h3>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart
              data={sorted}
              layout="vertical"
              margin={{ left: 70, right: 20 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#F0F4F8" horizontal={false} />
              <XAxis
                type="number"
                tick={{ fontSize: 11, fill: '#718096' }}
                tickFormatter={(v) => `$${v}`}
              />
              <YAxis
                type="category"
                dataKey="neighbourhood"
                tick={{ fontSize: 11, fill: '#2D3748' }}
                width={65}
              />
              <Tooltip formatter={(v) => [`$${v}`, 'Avg Price']} />
              <Bar dataKey="avg_price" radius={[0, 6, 6, 0]}>
                {sorted.map((_, i) => (
                  <Cell key={i} fill={CORAL_SHADES[i % CORAL_SHADES.length]} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </Card>

        {/* Radar chart */}
        <Card>
          <h3 className="font-display text-lg font-semibold text-slate mb-5">
            Price Profile (Radar)
          </h3>
          <ResponsiveContainer width="100%" height={300}>
            <RadarChart data={data}>
              <PolarGrid stroke="#E8EDF2" />
              <PolarAngleAxis
                dataKey="neighbourhood"
                tick={{ fontSize: 10, fill: '#718096' }}
              />
              <Radar
                name="Avg Price"
                dataKey="avg_price"
                stroke="#E8705A"
                fill="#E8705A"
                fillOpacity={0.25}
                strokeWidth={2}
              />
              <Tooltip formatter={(v) => [`$${v}`, 'Avg Price']} />
            </RadarChart>
          </ResponsiveContainer>
        </Card>
      </div>

      {/* Heatmap-style table */}
      <Card>
        <h3 className="font-display text-lg font-semibold text-slate mb-4">
          Price Heat Map — {city}
        </h3>
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
          {sorted.map((n) => {
            const intensity = n.avg_price / maxPrice
            const bg = `rgba(232,112,90,${0.1 + intensity * 0.7})`
            const textCol = intensity > 0.6 ? 'text-white' : 'text-slate'
            return (
              <div
                key={n.neighbourhood}
                className={`rounded-xl p-3 text-center transition-transform hover:scale-105 cursor-default ${textCol}`}
                style={{ backgroundColor: bg }}
              >
                <p className="text-xs font-medium mb-1 leading-tight">
                  {n.neighbourhood}
                </p>
                <p className="font-mono font-bold text-lg">
                  ${n.avg_price.toFixed(0)}
                </p>
                <p className={`text-xs mt-0.5 ${intensity > 0.6 ? 'text-white/70' : 'text-muted'}`}>
                  {n.listing_count.toLocaleString()} listings
                </p>
              </div>
            )
          })}
        </div>
      </Card>
    </div>
  )
}
