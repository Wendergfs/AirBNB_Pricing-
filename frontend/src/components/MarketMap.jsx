import { MapContainer, TileLayer, CircleMarker, Popup } from 'react-leaflet'
import { Card, formatCurrency } from './ui'

function radiusFromPrice(price) {
  return Math.max(8, Math.min(24, Math.round(price / 18)))
}

function colorFromScore(score) {
  if (score >= 82) return '#10b981'
  if (score >= 68) return '#ff385c'
  return '#f59e0b'
}

export default function MarketMap({ points = [], currency = 'USD' }) {
  const center = points.length ? [points[0].latitude, points[0].longitude] : [40.71, -74.0]

  return (
    <Card className="h-[420px] overflow-hidden p-3">
      <MapContainer center={center} zoom={points.length > 4 ? 11 : 12} scrollWheelZoom className="h-full w-full">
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
              fillOpacity: 0.42,
            }}
          >
            <Popup>
              <div className="space-y-2 font-sans">
                <p className="font-semibold text-slate-900">{point.zone}</p>
                <p className="text-xs text-slate-500">{point.city}</p>
                <p className="text-sm text-slate-700">Avg price: {formatCurrency(point.avg_price, currency)}</p>
                <p className="text-sm text-slate-700">Predicted: {formatCurrency(point.predicted_price, currency)}</p>
                <p className="text-sm text-slate-700">Revenue: {formatCurrency(point.revenue_potential, currency)}</p>
              </div>
            </Popup>
          </CircleMarker>
        ))}
      </MapContainer>
    </Card>
  )
}
