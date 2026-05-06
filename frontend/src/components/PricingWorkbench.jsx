import { useEffect, useMemo, useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { Badge, Button, Card, Input, Select, formatCurrency } from './ui'
import { predictPrice, simulatePricing } from '../utils/api'
import { DEFAULT_CITY, DEFAULT_COUNTRY, findMarket, firstCityForCountry, getCityOptions, getCountryOptions } from '../utils/locations'

const baseForm = {
  city: DEFAULT_CITY,
  country: DEFAULT_COUNTRY,
  zone: 'Manhattan',
  property_type: 'Apartment',
  room_type: 'Entire home/apt',
  bedrooms: 2,
  bathrooms: 1,
  beds: 2,
  guests: 4,
  minimum_nights: 2,
  review_score: 4.7,
  review_count: 40,
  availability_365: 220,
  base_occupancy_rate: 0.72,
  season: 'shoulder',
  amenities: ['Wifi', 'Dedicated workspace'],
  superhost: true,
  instant_book: true,
}

export default function PricingWorkbench({ referenceData, propertySeed, title = 'Pricing Workbench', subtitle = 'Run a full recommendation with explainability and what-if scenarios.' }) {
  const marketLookup = useMemo(
    () => Object.fromEntries((referenceData?.markets || []).map((market) => [market.city, market])),
    [referenceData]
  )
  const countryOptions = useMemo(() => getCountryOptions(referenceData), [referenceData])

  const seeded = useMemo(() => {
    if (!propertySeed) return baseForm
    return {
      ...baseForm,
      city: propertySeed.city,
      country: propertySeed.country,
      zone: propertySeed.zone || baseForm.zone,
      property_type: propertySeed.property_type,
      room_type: propertySeed.room_type,
      bedrooms: propertySeed.bedrooms,
      bathrooms: propertySeed.bathrooms,
      beds: propertySeed.beds,
      guests: propertySeed.guests,
      minimum_nights: propertySeed.minimum_nights,
      review_score: propertySeed.review_score,
      review_count: propertySeed.review_count,
      availability_365: propertySeed.availability_365,
      base_occupancy_rate: propertySeed.base_occupancy_rate,
      amenities: propertySeed.amenities,
      superhost: propertySeed.is_superhost,
      instant_book: propertySeed.instant_book,
      property_id: propertySeed.id,
    }
  }, [propertySeed])

  const [form, setForm] = useState(seeded)
  const [result, setResult] = useState(null)
  const [simulation, setSimulation] = useState(null)
  const [loading, setLoading] = useState(false)

  const cityOptions = useMemo(() => getCityOptions(form.country, referenceData), [form.country, referenceData])

  useEffect(() => {
    setForm(seeded)
    setResult(null)
    setSimulation(null)
  }, [seeded])

  const activeMarket = marketLookup[form.city]
  const zoneOptions = activeMarket?.zones || [
    { label: 'Central', value: 'Central' },
    { label: 'Near downtown', value: 'Near downtown' },
    { label: 'Residential', value: 'Residential' },
    { label: 'Suburban', value: 'Suburban' },
  ]

  async function handlePredict(event) {
    event.preventDefault()
    setLoading(true)
    try {
      const prediction = await predictPrice(form)
      setResult(prediction)
      const scenarios = [
        { name: 'Add premium amenity bundle', overrides: { amenities: [...new Set([...form.amenities, 'Pool', 'Free parking'])] } },
        { name: 'Increase capacity', overrides: { guests: form.guests + 2, beds: form.beds + 1 } },
        { name: 'More conservative entry price setup', overrides: { season: 'low', base_occupancy_rate: Math.min(form.base_occupancy_rate + 0.05, 0.9) } },
      ]
      const whatIf = await simulatePricing({ baseline: form, scenarios })
      setSimulation(whatIf)
    } finally {
      setLoading(false)
    }
  }

  function toggleAmenity(value) {
    setForm((current) => ({
      ...current,
      amenities: current.amenities.includes(value)
        ? current.amenities.filter((item) => item !== value)
        : [...current.amenities, value],
    }))
  }

  const explainabilityBars = result
    ? [
        ...result.explanation.top_positive.map((item) => ({ ...item, fill: '#0891b2' })),
        ...result.explanation.top_negative.map((item) => ({ ...item, fill: '#f97316' })),
      ]
    : []

  return (
    <div className="grid gap-6 xl:grid-cols-[1.1fr,0.9fr]">
      <Card className="page-enter">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.3em] text-cyan-700">Engine</p>
            <h3 className="mt-2 font-display text-3xl text-slate-950">{title}</h3>
            <p className="mt-2 max-w-xl text-sm text-slate-500">{subtitle}</p>
          </div>
          <Badge tone="accent">ML + SHAP-style explanations</Badge>
        </div>

        <form className="mt-6 grid gap-4 md:grid-cols-2" onSubmit={handlePredict}>
          <Select
            label="Country"
            value={form.country}
            onChange={(event) => {
              const nextCountry = event.target.value
              const nextCity = firstCityForCountry(nextCountry, referenceData) || form.city
              const nextMarket = findMarket(referenceData, nextCity, nextCountry)
              setForm((current) => ({
                ...current,
                country: nextCountry,
                city: nextCity,
                zone: nextMarket?.zones?.[0]?.value || 'Central',
              }))
            }}
          >
            {countryOptions.map((country) => (
              <option key={country.value} value={country.value}>{country.label}</option>
            ))}
          </Select>
          <Input
            label="City"
            list="pricing-city-options"
            value={form.city}
            onChange={(event) => {
              const nextCity = event.target.value
              const nextMarket = findMarket(referenceData, nextCity, form.country) || marketLookup[nextCity]
              setForm((current) => ({
                ...current,
                city: nextCity,
                country: nextMarket?.country || current.country,
                zone: nextMarket?.zones?.[0]?.value || current.zone,
              }))
            }}
          />
          <datalist id="pricing-city-options">
            {cityOptions.map((city) => (
              <option key={city.value} value={city.value} />
            ))}
          </datalist>
          <Select label="Zone" value={form.zone} onChange={(event) => setForm((current) => ({ ...current, zone: event.target.value }))}>
            {zoneOptions.map((zone) => (
              <option key={zone.value} value={zone.value}>{zone.label}</option>
            ))}
          </Select>
          <Select label="Property type" value={form.property_type} onChange={(event) => setForm((current) => ({ ...current, property_type: event.target.value }))}>
            {(referenceData?.property_types || []).map((item) => (
              <option key={item.value} value={item.value}>{item.label}</option>
            ))}
          </Select>
          <Select label="Room type" value={form.room_type} onChange={(event) => setForm((current) => ({ ...current, room_type: event.target.value }))}>
            {(referenceData?.room_types || []).map((item) => (
              <option key={item.value} value={item.value}>{item.label}</option>
            ))}
          </Select>
          <Input label="Guests" type="number" value={form.guests} onChange={(event) => setForm((current) => ({ ...current, guests: Number(event.target.value) }))} />
          <Input label="Bedrooms" type="number" step="0.5" value={form.bedrooms} onChange={(event) => setForm((current) => ({ ...current, bedrooms: Number(event.target.value) }))} />
          <Input label="Bathrooms" type="number" step="0.5" value={form.bathrooms} onChange={(event) => setForm((current) => ({ ...current, bathrooms: Number(event.target.value) }))} />
          <Input label="Review score" type="number" step="0.1" value={form.review_score} onChange={(event) => setForm((current) => ({ ...current, review_score: Number(event.target.value) }))} />
          <Input label="Review count" type="number" value={form.review_count} onChange={(event) => setForm((current) => ({ ...current, review_count: Number(event.target.value) }))} />
          <Input label="Occupancy target" type="number" step="0.01" value={form.base_occupancy_rate} onChange={(event) => setForm((current) => ({ ...current, base_occupancy_rate: Number(event.target.value) }))} />
          <Select label="Season" value={form.season} onChange={(event) => setForm((current) => ({ ...current, season: event.target.value }))}>
            <option value="low">Low</option>
            <option value="shoulder">Shoulder</option>
            <option value="high">High</option>
            <option value="peak">Peak</option>
          </Select>
          <div className="flex items-end">
            <Button tone="accent" className="w-full" disabled={loading} type="submit">
              {loading ? 'Running pricing engine…' : 'Generate pricing plan'}
            </Button>
          </div>
        </form>

        <div className="mt-6">
          <p className="text-sm font-medium text-slate-700">Amenity levers</p>
          <div className="mt-3 flex flex-wrap gap-2">
            {(referenceData?.amenities || []).slice(0, 10).map((item) => (
              <button
                key={item.value}
                type="button"
                onClick={() => toggleAmenity(item.value)}
                className={`rounded-full px-3 py-1.5 text-xs font-semibold transition ${
                  form.amenities.includes(item.value)
                    ? 'bg-cyan-600 text-white'
                    : 'bg-slate-900/5 text-slate-600 hover:bg-slate-900/10'
                }`}
              >
                {item.label}
              </button>
            ))}
          </div>
        </div>
      </Card>

      <div className="grid gap-6">
        <Card className="page-enter">
          {!result ? (
            <div className="flex min-h-[220px] items-center justify-center text-sm text-slate-500">
              Run the engine to reveal pricing, confidence, revenue, and explainability.
            </div>
          ) : (
            <div className="space-y-5">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-[0.3em] text-slate-500">Recommended nightly price</p>
                  <h4 className="mt-2 text-4xl font-semibold text-slate-950">
                    {formatCurrency(result.predicted_price_local, result.currency)}
                  </h4>
                  <p className="mt-2 text-sm text-slate-500">
                    Confidence band {formatCurrency(result.confidence_interval.low, result.currency)} to {formatCurrency(result.confidence_interval.high, result.currency)}
                  </p>
                </div>
                <Badge tone={result.market_position === 'above_market' ? 'warning' : result.market_position === 'below_market' ? 'success' : 'accent'}>
                  {result.market_position.replace('_', ' ')}
                </Badge>
              </div>
              <div className="grid gap-3 md:grid-cols-2">
                <div className="rounded-2xl bg-slate-950 p-4 text-white">
                  <p className="text-xs uppercase tracking-[0.3em] text-slate-300">Competitiveness</p>
                  <p className="mt-3 text-3xl font-semibold">{result.competitiveness_score}</p>
                </div>
                <div className="rounded-2xl bg-cyan-50 p-4">
                  <p className="text-xs uppercase tracking-[0.3em] text-cyan-700">Monthly revenue</p>
                  <p className="mt-3 text-3xl font-semibold text-slate-950">
                    {formatCurrency(result.revenue_estimate.projected_monthly_revenue, result.currency)}
                  </p>
                </div>
              </div>
              <div className="rounded-2xl border border-slate-200 p-4">
                <p className="text-sm font-semibold text-slate-900">Dynamic pricing band</p>
                <p className="mt-2 text-sm text-slate-500">{result.dynamic_pricing.strategy_note}</p>
                <div className="mt-4 grid grid-cols-2 gap-3 text-sm text-slate-600">
                  <p>Weekend: {formatCurrency(result.dynamic_pricing.weekend_price, result.currency)}</p>
                  <p>Peak season: {formatCurrency(result.dynamic_pricing.peak_season_price, result.currency)}</p>
                  <p>Floor: {formatCurrency(result.dynamic_pricing.min_price, result.currency)}</p>
                  <p>Ceiling: {formatCurrency(result.dynamic_pricing.max_price, result.currency)}</p>
                </div>
              </div>
            </div>
          )}
        </Card>

        {result && (
          <Card className="page-enter">
            <p className="text-sm font-semibold text-slate-900">Explainability</p>
            <p className="mt-2 text-sm text-slate-500">{result.explanation.summary}</p>
            <div className="mt-4 h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={explainabilityBars}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="feature" tick={{ fontSize: 11 }} angle={-12} textAnchor="end" interval={0} height={70} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip formatter={(value) => formatCurrency(value, result.currency)} />
                  <Bar dataKey="impact">
                    {explainabilityBars.map((item) => (
                      <Cell key={item.feature} fill={item.fill} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Card>
        )}

        {simulation && (
          <Card className="page-enter">
            <p className="text-sm font-semibold text-slate-900">What-if simulator</p>
            <div className="mt-4 space-y-3">
              {simulation.scenarios.map((scenario) => (
                <div key={scenario.name} className="rounded-2xl border border-slate-200 p-4">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <p className="font-semibold text-slate-900">{scenario.name}</p>
                      <p className="text-sm text-slate-500">
                        Price delta {formatCurrency(scenario.price_delta, result.currency)} · Revenue delta {formatCurrency(scenario.revenue_delta, result.currency)}
                      </p>
                    </div>
                    <Badge tone={scenario.price_delta >= 0 ? 'success' : 'warning'}>
                      {scenario.price_delta >= 0 ? 'Upside' : 'Trade-off'}
                    </Badge>
                  </div>
                </div>
              ))}
            </div>
            <div className="mt-6 h-60">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={result.forecast}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="period" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip formatter={(value) => formatCurrency(value, result.currency)} />
                  <Line type="monotone" dataKey="expected_price" stroke="#0f172a" strokeWidth={2.5} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </Card>
        )}
      </div>
    </div>
  )
}
