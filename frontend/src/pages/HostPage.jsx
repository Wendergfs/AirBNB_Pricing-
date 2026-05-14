import { useEffect, useMemo, useState } from 'react'
import { Heart, ImagePlus, MapPin, Plus, SlidersHorizontal, Sparkles, Star, Trash2 } from 'lucide-react'
import MarketMap from '../components/MarketMap'
import PricingWorkbench from '../components/PricingWorkbench'
import {
  Badge,
  Button,
  Card,
  EmptyState,
  Input,
  LoadingState,
  SectionTitle,
  Select,
  Textarea,
  formatCurrency,
} from '../components/ui'
import { useAuth } from '../context/useAuth'
import {
  createProperty,
  createDemoProperties,
  deleteProperty,
  fetchDashboard,
  fetchProperties,
  fetchPropertyTypes,
  fetchReferenceData,
  fetchZones,
} from '../utils/api'
import { getStoredToken } from '../utils/authStorage'
import { DEFAULT_CITY, DEFAULT_COUNTRY, findMarket, firstCityForCountry, getCityOptions, getCountryOptions } from '../utils/locations'

const emptyProperty = {
  title: '',
  description: '',
  image_url: '',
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
  base_occupancy_rate: 0.72,
  review_score: 4.7,
  review_count: 35,
  availability_365: 220,
  amenities: ['Wifi', 'Dedicated workspace'],
  is_superhost: true,
  instant_book: true,
}

const imageThemes = [
  'from-rose-300 via-rose-400 to-orange-300',
  'from-amber-200 via-orange-300 to-rose-300',
  'from-cyan-200 via-sky-300 to-indigo-300',
  'from-emerald-200 via-teal-300 to-cyan-300',
]

function propertyTheme(id) {
  return imageThemes[id % imageThemes.length]
}

export default function HostPage() {
  const { token, user, loading: authLoading } = useAuth()
  const resolvedToken = token || getStoredToken()
  const [referenceData, setReferenceData] = useState(null)
  const [propertyTypeOptions, setPropertyTypeOptions] = useState([])
  const [zoneOptions, setZoneOptions] = useState([])
  const [properties, setProperties] = useState([])
  const [dashboard, setDashboard] = useState(null)
  const [selectedPropertyId, setSelectedPropertyId] = useState(null)
  const [filters, setFilters] = useState({
    country: 'all',
    city: DEFAULT_CITY,
    propertyType: 'all',
    guests: 'all',
  })
  const [form, setForm] = useState(emptyProperty)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [seeding, setSeeding] = useState(false)
  const [error, setError] = useState('')

  const countryOptions = useMemo(() => getCountryOptions(referenceData), [referenceData])
  const formCityOptions = useMemo(() => getCityOptions(form.country, referenceData), [form.country, referenceData])
  const filterCityOptions = useMemo(() => {
    if (filters.country !== 'all') return getCityOptions(filters.country, referenceData)
    const seen = new Set()
    return [
      ...(referenceData?.markets || []).map((market) => ({ label: market.city, value: market.city, country: market.country })),
      ...properties.map((property) => ({ label: property.city, value: property.city })),
    ].filter((item) => {
      const key = item.value.toLowerCase()
      if (seen.has(key)) return false
      seen.add(key)
      return true
    })
  }, [filters.country, properties, referenceData])

  const performanceById = useMemo(
    () => Object.fromEntries((dashboard?.property_performance || []).map((item) => [item.property_id, item])),
    [dashboard]
  )

  const selectedProperty = useMemo(
    () => properties.find((item) => item.id === selectedPropertyId) || null,
    [properties, selectedPropertyId]
  )

  const filteredProperties = useMemo(() => {
    return properties.filter((property) => {
      if (filters.city !== 'all' && property.city !== filters.city) return false
      if (filters.country !== 'all' && property.country !== filters.country) return false
      if (filters.propertyType !== 'all' && property.property_type !== filters.propertyType) return false
      if (filters.guests !== 'all' && property.guests < Number(filters.guests)) return false
      return true
    })
  }, [filters, properties])

  const portfolioStats = useMemo(() => {
    const performanceRows = filteredProperties
      .map((property) => performanceById[property.id])
      .filter(Boolean)
    const totalRevenue = performanceRows.reduce((sum, item) => sum + item.monthly_revenue, 0)
    const avgPrice = performanceRows.length
      ? performanceRows.reduce((sum, item) => sum + item.recommended_price, 0) / performanceRows.length
      : 0
    const avgOccupancy = performanceRows.length
      ? performanceRows.reduce((sum, item) => sum + item.occupancy_rate, 0) / performanceRows.length
      : 0
    return {
      totalRevenue,
      avgPrice,
      avgOccupancy,
    }
  }, [filteredProperties, performanceById])

  async function loadWorkspace(activeCity = filters.city) {
    setLoading(true)
    setError('')
    try {
      const [reference, propertyTypes, zones, propertyRows, dashboardPayload] = await Promise.all([
        fetchReferenceData(),
        fetchPropertyTypes(),
        fetchZones(activeCity === 'all' ? undefined : activeCity, filters.country === 'all' ? undefined : filters.country),
        fetchProperties(undefined, resolvedToken),
        fetchDashboard(activeCity === 'all' ? DEFAULT_CITY : activeCity, filters.country === 'all' ? DEFAULT_COUNTRY : filters.country),
      ])
      setReferenceData(reference)
      setPropertyTypeOptions(propertyTypes)
      setZoneOptions(zones)
      setProperties(propertyRows)
      setDashboard(dashboardPayload)
      setForm((current) => ({
        ...current,
        city: activeCity === 'all' ? current.city : activeCity,
        country: filters.country === 'all' ? current.country : filters.country,
        zone: zones[0]?.value || current.zone,
      }))
      if (!selectedPropertyId && propertyRows[0]) {
        setSelectedPropertyId(propertyRows[0].id)
      }
    } catch (err) {
      setProperties([])
      setError(err?.response?.data?.detail || 'Unable to load host workspace.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (authLoading || !resolvedToken || !user) return
    loadWorkspace(filters.city)
  }, [authLoading, resolvedToken, user])

  useEffect(() => {
    if (authLoading || !resolvedToken || !user) return
    fetchZones(form.city, form.country).then(setZoneOptions)
  }, [authLoading, form.city, form.country, resolvedToken, user])

  useEffect(() => {
    if (authLoading || !resolvedToken || !user) return
    fetchDashboard(filters.city === 'all' ? DEFAULT_CITY : filters.city, filters.country === 'all' ? DEFAULT_COUNTRY : filters.country)
      .then(setDashboard)
      .catch(() => {})
  }, [authLoading, filters.city, filters.country, resolvedToken, user])

  async function handleCreate(event) {
    event.preventDefault()
    setSaving(true)
    setError('')
    try {
      const created = await createProperty(form, resolvedToken)
      setProperties((current) => [created, ...current])
      setSelectedPropertyId(created.id)
      setForm((current) => ({
        ...emptyProperty,
        city: current.city,
        country: current.country,
        zone: current.zone,
      }))
      await loadWorkspace(filters.city)
    } catch (err) {
      setError(err?.response?.data?.detail || 'Property creation failed.')
    } finally {
      setSaving(false)
    }
  }

  function handleImageFile(event) {
    const file = event.target.files?.[0]
    if (!file) return
    const reader = new FileReader()
    reader.onload = () => {
      setForm((current) => ({ ...current, image_url: String(reader.result || '') }))
    }
    reader.readAsDataURL(file)
  }

  async function handleSeedDemo() {
    setSeeding(true)
    setError('')
    try {
      await createDemoProperties(resolvedToken)
      await loadWorkspace(filters.city)
    } catch (err) {
      setError(err?.response?.data?.detail || 'Unable to add demo listings.')
    } finally {
      setSeeding(false)
    }
  }

  async function handleDelete(propertyId) {
    try {
      await deleteProperty(propertyId, resolvedToken)
      setProperties((current) => current.filter((item) => item.id !== propertyId))
      if (selectedPropertyId === propertyId) {
        setSelectedPropertyId(null)
      }
    } catch (err) {
      setError(err?.response?.data?.detail || 'Unable to remove property.')
    }
  }

  if (loading) {
    return <LoadingState label="Preparing host workspace..." />
  }

  return (
    <div className="space-y-8 page-enter">
      <section className="airbnb-hero overflow-hidden rounded-[36px] px-7 py-8 text-white shadow-soft md:px-10 md:py-10">
        <div className="grid gap-8 xl:grid-cols-[1.1fr,0.9fr]">
          <div>
            <Badge tone="neutral">Host control center</Badge>
            <h1 className="mt-5 max-w-3xl font-display text-4xl leading-tight md:text-6xl">
              Run your Airbnb portfolio like a premium revenue business.
            </h1>
            <p className="mt-4 max-w-2xl text-sm text-white/85 md:text-base">
              Browse listings with an Airbnb-style grid, compare market positioning, and push each property into the pricing engine with live explainability.
            </p>
            <div className="mt-8 grid gap-4 sm:grid-cols-3">
              <div className="rounded-[28px] bg-white/14 p-5 backdrop-blur">
                <p className="text-xs uppercase tracking-[0.3em] text-white/70">Avg nightly</p>
                <p className="mt-3 text-3xl font-semibold">{formatCurrency(portfolioStats.avgPrice || dashboard?.kpis?.[0]?.value || 0)}</p>
              </div>
              <div className="rounded-[28px] bg-white/14 p-5 backdrop-blur">
                <p className="text-xs uppercase tracking-[0.3em] text-white/70">Portfolio revenue</p>
                <p className="mt-3 text-3xl font-semibold">{formatCurrency(portfolioStats.totalRevenue)}</p>
              </div>
              <div className="rounded-[28px] bg-white/14 p-5 backdrop-blur">
                <p className="text-xs uppercase tracking-[0.3em] text-white/70">Avg occupancy</p>
                <p className="mt-3 text-3xl font-semibold">{(portfolioStats.avgOccupancy * 100).toFixed(0)}%</p>
              </div>
            </div>
          </div>

          <div className="rounded-[32px] bg-white p-6 text-slate-950 shadow-soft">
            <div className="flex items-center gap-3">
              <div className="flex h-11 w-11 items-center justify-center rounded-full bg-rose-50 text-rose-500">
                <SlidersHorizontal className="h-5 w-5" />
              </div>
              <div>
                <p className="text-sm font-semibold">Portfolio filters</p>
                <p className="text-sm text-slate-500">Segment your listings before jumping into pricing.</p>
              </div>
            </div>
            <div className="mt-5 grid gap-4 md:grid-cols-4">
              <Select
                label="Country"
                value={filters.country}
                onChange={(event) => {
                  const nextCountry = event.target.value
                  setFilters((current) => ({
                    ...current,
                    country: nextCountry,
                    city: nextCountry === 'all' ? 'all' : firstCityForCountry(nextCountry, referenceData) || 'all',
                  }))
                }}
              >
                <option value="all">All countries</option>
                {countryOptions.map((country) => (
                  <option key={country.value} value={country.value}>{country.label}</option>
                ))}
              </Select>
              <Select label="City" value={filters.city} onChange={(event) => setFilters((current) => ({ ...current, city: event.target.value }))}>
                <option value="all">All cities</option>
                {filterCityOptions.map((city) => (
                  <option key={city.value} value={city.value}>{city.label}</option>
                ))}
              </Select>
              <Select
                label="Property type"
                value={filters.propertyType}
                onChange={(event) => setFilters((current) => ({ ...current, propertyType: event.target.value }))}
              >
                <option value="all">All types</option>
                {propertyTypeOptions.map((item) => (
                  <option key={item.value} value={item.value}>{item.label}</option>
                ))}
              </Select>
              <Select label="Guests" value={filters.guests} onChange={(event) => setFilters((current) => ({ ...current, guests: event.target.value }))}>
                <option value="all">Any size</option>
                <option value="2">2+ guests</option>
                <option value="4">4+ guests</option>
                <option value="6">6+ guests</option>
              </Select>
            </div>
          </div>
        </div>
      </section>

      <SectionTitle
        eyebrow="Listing gallery"
        title="Airbnb-style portfolio browse"
        description="Select a property card to open its pricing simulator and explainability stack."
        actions={
          <Button type="button" tone="accent" onClick={handleSeedDemo} disabled={seeding}>
            <span className="inline-flex items-center gap-2">
              <Sparkles className="h-4 w-4" />
              {seeding ? 'Adding listings...' : 'Auto-add demo listings'}
            </span>
          </Button>
        }
      />

      {error && (
        <div className="rounded-[28px] border border-rose-200 bg-rose-50 px-5 py-4 text-sm text-rose-700">
          {error}
        </div>
      )}

      <div className="grid gap-6 xl:grid-cols-[1.1fr,0.9fr]">
        <div className="grid gap-5 md:grid-cols-2">
          {filteredProperties.length ? (
            filteredProperties.map((property) => {
              const performance = performanceById[property.id]
              return (
                <div
                  key={property.id}
                  onClick={() => setSelectedPropertyId(property.id)}
                  onKeyDown={(event) => {
                    if (event.key === 'Enter' || event.key === ' ') {
                      event.preventDefault()
                      setSelectedPropertyId(property.id)
                    }
                  }}
                  role="button"
                  tabIndex={0}
                  className={`overflow-hidden rounded-[30px] border text-left transition hover:-translate-y-1 hover:shadow-soft ${
                    selectedPropertyId === property.id ? 'border-rose-300 bg-rose-50/60' : 'border-slate-200 bg-white'
                  }`}
                >
                  <div className={`listing-image relative h-56 overflow-hidden bg-gradient-to-br ${propertyTheme(property.id)} p-5 text-white`}>
                    {property.image_url ? (
                      <img src={property.image_url} alt={property.title} className="absolute inset-0 h-full w-full object-cover" />
                    ) : null}
                    <div className="absolute inset-0 bg-gradient-to-b from-black/10 via-black/5 to-black/55" />
                    <div className="relative z-10">
                    <div className="flex items-start justify-between">
                      <Badge tone="neutral">{property.property_type}</Badge>
                      <button type="button" className="flex h-10 w-10 items-center justify-center rounded-full bg-white/15 backdrop-blur">
                        <Heart className="h-4 w-4" />
                      </button>
                    </div>
                    <div className="mt-24 flex items-end justify-between">
                      <div>
                        <p className="text-xs uppercase tracking-[0.3em] text-white/70">{property.city}</p>
                        <h3 className="mt-2 text-2xl font-semibold">{property.title}</h3>
                      </div>
                      <div className="rounded-full bg-white/15 px-3 py-2 text-sm font-semibold backdrop-blur">
                        {formatCurrency(performance?.recommended_price || 0)}
                      </div>
                    </div>
                    </div>
                  </div>
                  <div className="space-y-4 p-5">
                    <div className="flex items-center justify-between gap-3">
                      <div className="flex items-center gap-2 text-sm text-slate-500">
                        <MapPin className="h-4 w-4 text-rose-500" />
                        <span>{property.zone || 'Primary zone'}</span>
                      </div>
                      <div className="flex items-center gap-1 text-sm font-medium text-slate-700">
                        <Star className="h-4 w-4 fill-amber-300 text-amber-300" />
                        {property.review_score}
                      </div>
                    </div>
                    <div className="grid grid-cols-3 gap-3 rounded-[24px] bg-slate-50 p-4 text-sm">
                      <div>
                        <p className="text-slate-400">Guests</p>
                        <p className="mt-1 font-semibold text-slate-900">{property.guests}</p>
                      </div>
                      <div>
                        <p className="text-slate-400">Occupancy</p>
                        <p className="mt-1 font-semibold text-slate-900">{performance ? `${(performance.occupancy_rate * 100).toFixed(0)}%` : 'N/A'}</p>
                      </div>
                      <div>
                        <p className="text-slate-400">Revenue</p>
                        <p className="mt-1 font-semibold text-slate-900">{formatCurrency(performance?.monthly_revenue || 0)}</p>
                      </div>
                    </div>
                    <div className="flex items-center justify-between">
                      <Badge tone={performance?.market_position === 'above_market' ? 'warning' : performance?.market_position === 'below_market' ? 'success' : 'accent'}>
                        {(performance?.market_position || 'at_market').replace('_', ' ')}
                      </Badge>
                      <button
                        type="button"
                        onClick={(event) => {
                          event.stopPropagation()
                          handleDelete(property.id)
                        }}
                        className="inline-flex items-center gap-2 text-sm font-semibold text-rose-600"
                      >
                        <Trash2 className="h-4 w-4" />
                        Remove
                      </button>
                    </div>
                  </div>
                </div>
              )
            })
          ) : (
            <EmptyState
              title="No listings match this filter"
              description="Adjust the filters or create a new property to populate your Airbnb-style gallery."
            />
          )}
        </div>

        <div className="space-y-6">
          <Card className="p-6">
            <div className="flex items-center gap-3">
              <div className="flex h-11 w-11 items-center justify-center rounded-full bg-rose-50 text-rose-500">
                <Plus className="h-5 w-5" />
              </div>
              <div>
                <p className="text-sm font-semibold text-slate-900">Add a new listing</p>
                <p className="text-sm text-slate-500">Create a polished card-ready property record for pricing.</p>
              </div>
            </div>

            <form className="mt-6 grid gap-4 md:grid-cols-2" onSubmit={handleCreate}>
              <Input label="Title" value={form.title} onChange={(event) => setForm((current) => ({ ...current, title: event.target.value }))} className="md:col-span-2" />
              <Textarea label="Description" value={form.description} onChange={(event) => setForm((current) => ({ ...current, description: event.target.value }))} className="md:col-span-2" />
              <div className="md:col-span-2">
                <label className="flex cursor-pointer flex-col items-center justify-center rounded-[24px] border border-dashed border-rose-200 bg-rose-50/60 p-5 text-center transition hover:bg-rose-50">
                  <ImagePlus className="h-6 w-6 text-rose-600" />
                  <span className="mt-2 text-sm font-semibold text-slate-900">{form.image_url ? 'Change listing image' : 'Upload listing image'}</span>
                  <span className="mt-1 text-xs text-slate-500">Used in the property card and AI context.</span>
                  <input type="file" accept="image/*" className="hidden" onChange={handleImageFile} />
                </label>
                {form.image_url ? (
                  <img src={form.image_url} alt="Listing preview" className="mt-3 h-40 w-full rounded-[22px] object-cover" />
                ) : null}
              </div>
              <Select
                label="Country"
                value={form.country}
                onChange={(event) => {
                  const nextCountry = event.target.value
                  const nextCity = firstCityForCountry(nextCountry, referenceData) || form.city
                  const market = findMarket(referenceData, nextCity, nextCountry)
                  setForm((current) => ({
                    ...current,
                    country: nextCountry,
                    city: nextCity,
                    zone: market?.zones?.[0]?.value || 'Central',
                  }))
                }}
              >
                {countryOptions.map((country) => (
                  <option key={country.value} value={country.value}>{country.label}</option>
                ))}
              </Select>
              <Input
                label="City"
                list="host-city-options"
                value={form.city}
                onChange={(event) => {
                  const nextCity = event.target.value
                  const market = findMarket(referenceData, nextCity, form.country)
                  setForm((current) => ({
                    ...current,
                    city: nextCity,
                    country: market?.country || current.country,
                    zone: market?.zones?.[0]?.value || current.zone,
                  }))
                }}
              />
              <datalist id="host-city-options">
                {formCityOptions.map((city) => (
                  <option key={city.value} value={city.value} />
                ))}
              </datalist>
              <Select label="Zone" value={form.zone} onChange={(event) => setForm((current) => ({ ...current, zone: event.target.value }))}>
                {zoneOptions.map((zone) => (
                  <option key={zone.value} value={zone.value}>{zone.label}</option>
                ))}
              </Select>
              <Select label="Property type" value={form.property_type} onChange={(event) => setForm((current) => ({ ...current, property_type: event.target.value }))}>
                {propertyTypeOptions.map((item) => (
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
              <div className="md:col-span-2">
                <Button tone="accent" type="submit" className="w-full" disabled={saving}>
                  {saving ? 'Creating listing...' : 'Create listing'}
                </Button>
              </div>
            </form>
          </Card>

          <div>
            <SectionTitle
              eyebrow="Map"
              title="Neighborhood pricing map"
              description="Open the market layer to compare each area against your current portfolio."
            />
            <div className="mt-4 map-shell">
              <MarketMap points={dashboard?.market_map || []} />
            </div>
          </div>
        </div>
      </div>

      <PricingWorkbench
        referenceData={referenceData}
        propertySeed={selectedProperty}
        title="Live pricing and what-if simulator"
        subtitle="Test amenities, capacity, and seasonality like a revenue manager while keeping the Airbnb-style browsing context above."
      />
    </div>
  )
}
