import { useState } from 'react'
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, Legend, ResponsiveContainer,
} from 'recharts'
import { Card, SectionTitle, LoadingState, ErrorState, Select } from '../components/ui'
import { useAsync } from '../hooks/useAsync'
import { fetchPriceTrends } from '../utils/api'

const ALL_CITIES = [
  'New York','London','Paris','Amsterdam','Barcelona',
  'Berlin','Tokyo','Sydney','Toronto','Los Angeles',
]

const COLORS = [
  '#E8705A','#2D3748','#F2A896','#4A90D9','#68D391',
  '#F6AD55','#9F7AEA','#FC8181','#4FD1C5','#F687B3',
]

function pivotTrends(data) {
  const map = {}
  data.forEach(({ month, avg_price, city }) => {
    if (!map[month]) map[month] = { month }
    map[month][city] = avg_price
  })
  return Object.values(map)
}

export default function TrendsPage() {
  const [selectedCities, setSelectedCities] = useState(
    ['New York','London','Paris']
  )

  const { data, loading, error } = useAsync(
    () => fetchPriceTrends(null),
    []
  )

  const toggle = (city) =>
    setSelectedCities((prev) =>
      prev.includes(city)
        ? prev.filter((c) => c !== city)
        : [...prev, city]
    )

  if (loading) return <LoadingState text="Loading price trends…" />
  if (error)   return <ErrorState message={error} />

  const pivoted = pivotTrends(
    data.filter((d) => selectedCities.includes(d.city))
  )

  return (
    <div className="animate-fade-in">
      <SectionTitle sub="Monthly average nightly prices across cities for the past 12 months">
        Price Trends
      </SectionTitle>

      {/* City toggles */}
      <Card className="mb-5">
        <p className="text-xs font-medium text-muted uppercase tracking-wider mb-3">
          Select Cities
        </p>
        <div className="flex flex-wrap gap-2">
          {ALL_CITIES.map((city, i) => (
            <button
              key={city}
              onClick={() => toggle(city)}
              className={`px-3 py-1.5 rounded-full text-xs font-medium transition-all ${
                selectedCities.includes(city)
                  ? 'text-white shadow-sm'
                  : 'bg-slate-100 text-muted hover:bg-slate-200'
              }`}
              style={
                selectedCities.includes(city)
                  ? { backgroundColor: COLORS[i % COLORS.length] }
                  : {}
              }
            >
              {city}
            </button>
          ))}
        </div>
      </Card>

      {/* Line chart */}
      <Card className="mb-5">
        <h3 className="font-display text-lg font-semibold text-slate mb-5">
          Monthly Price Trends
        </h3>
        <ResponsiveContainer width="100%" height={380}>
          <LineChart data={pivoted} margin={{ left: 10, right: 20 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#F0F4F8" />
            <XAxis dataKey="month" tick={{ fontSize: 11, fill: '#718096' }} />
            <YAxis
              tick={{ fontSize: 11, fill: '#718096' }}
              tickFormatter={(v) => `$${v}`}
            />
            <Tooltip formatter={(v) => [`$${v}`, '']} />
            <Legend
              wrapperStyle={{ fontSize: 12, paddingTop: 12 }}
            />
            {selectedCities.map((city, i) => (
              <Line
                key={city}
                type="monotone"
                dataKey={city}
                stroke={COLORS[ALL_CITIES.indexOf(city) % COLORS.length]}
                strokeWidth={2}
                dot={{ r: 3 }}
                activeDot={{ r: 5 }}
              />
            ))}
          </LineChart>
        </ResponsiveContainer>
      </Card>

      {/* Seasonality note */}
      <Card className="bg-coral/5 border-coral/20">
        <p className="text-sm text-slate">
          <span className="font-semibold text-coral">Seasonality insight: </span>
          Prices typically peak in July–August (summer travel) and dip in
          January–February across most cities. London and New York show the
          most consistent year-round demand.
        </p>
      </Card>
    </div>
  )
}
