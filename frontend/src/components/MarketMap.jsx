import { useEffect, useMemo } from 'react'
import { CircleMarker, MapContainer, Popup, TileLayer, useMap } from 'react-leaflet'
import { Badge, Card, EmptyState, formatCurrency } from './ui'

function radiusFromPrice(price) {
  return Math.max(8, Math.min(24, Math.round(price / 18)))
}

function colorFromScore(score) {
  if (score >= 82) return '#10b981'
  if (score >= 68) return '#ff385c'
  return '#f59e0b'
}

function MapViewport({ points }) {
  const map = useMap()

  useEffect(() => {
    if (!points.length) return
    const bounds = points.map((point) => [point.latitude, point.longitude])
    map.fitBounds(bounds, { padding: [42, 42], maxZoom: 13 })
    map.invalidateSize()
  }, [map, points])

  return null
}

export default function MarketMap({ points = [], currency, title = 'Neighborhood pricing map' }) {
  const center = useMemo(
    () => (points.length ? [points[0].latitude, points[0].longitude] : [36.8065, 10.1815]),
    [points]
  )
  const activeCurrency = currency || points[0]?.currency || 'USD'
  const rankedPoints = useMemo(
    () => [...points].sort((a, b) => b.competitiveness_score - a.competitiveness_score),
    [points]
  )

  if (!points.length) {
    return (
      <EmptyState
        title="No neighborhood data"
        description="Pick a supported market with pricing data to load zone-level map signals."
      />
    )
  }

  return (
    <Card className="overflow-hidden p-3">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-3 px-1">
        <div>
          <p className="text-sm font-semibold text-slate-900">{title}</p>
          <p className="text-xs text-slate-500">{points[0].city} - {points.length} priced zones with revenue and risk signals</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Badge tone="success">Strong</Badge>
          <Badge tone="accent">Balanced</Badge>
          <Badge tone="warning">Watch</Badge>
        </div>
      </div>

      <div className="grid gap-4 xl:grid-cols-[1fr,310px]">
        <div className="h-[460px] overflow-hidden rounded-[22px] border border-slate-200">
          <MapContainer center={center} zoom={points.length > 4 ? 11 : 12} scrollWheelZoom className="h-full w-full">
            <MapViewport points={points} />
            <TileLayer
              attribution='&copy; OpenStreetMap contributors'
              url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            />
            {points.map((point) => (
              <CircleMarker
                key={point.id}
                center={[point.latitude, point.longitude]}
                radius={radiusFromPrice(point.avg_price)}
                pathOptions={{
                  color: colorFromScore(point.competitiveness_score),
                  fillColor: colorFromScore(point.competitiveness_score),
                  fillOpacity: 0.46,
                  weight: 2,
                }}
              >
                <Popup>
                  <div className="space-y-2 font-sans">
                    <p className="font-semibold text-slate-900">{point.zone}</p>
                    <p className="text-xs text-slate-500">{point.city}</p>
                    <p className="text-sm text-slate-700">Avg price: {formatCurrency(point.avg_price, activeCurrency)}</p>
                    <p className="text-sm text-slate-700">Predicted: {formatCurrency(point.predicted_price, activeCurrency)}</p>
                    <p className="text-sm text-slate-700">Revenue: {formatCurrency(point.revenue_potential, activeCurrency)}</p>
                    <p className="text-sm text-slate-700">Occupancy: {(point.occupancy_rate * 100).toFixed(0)}%</p>
                    <p className="text-sm text-slate-700">Score: {point.competitiveness_score}</p>
                  </div>
                </Popup>
              </CircleMarker>
            ))}
          </MapContainer>
        </div>

        <div className="rounded-[22px] border border-slate-200 bg-slate-50 p-4">
          <p className="text-xs font-semibold uppercase tracking-[0.24em] text-slate-400">Top zones</p>
          <div className="mt-4 space-y-3">
            {rankedPoints.slice(0, 5).map((point, index) => (
              <div key={point.id} className="rounded-2xl bg-white p-3 shadow-sm">
                <div className="flex items-center justify-between gap-3">
                  <p className="font-semibold text-slate-900">{index + 1}. {point.zone}</p>
                  <span className="rounded-full bg-rose-50 px-2 py-1 text-xs font-semibold text-rose-600">{point.competitiveness_score}</span>
                </div>
                <div className="mt-2 grid grid-cols-2 gap-2 text-xs text-slate-500">
                  <span>ADR {formatCurrency(point.avg_price, activeCurrency)}</span>
                  <span>Occ. {(point.occupancy_rate * 100).toFixed(0)}%</span>
                  <span className="col-span-2">Monthly potential {formatCurrency(point.revenue_potential, activeCurrency)}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </Card>
  )
}
