import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, Heart, MapPinned, Search, Sparkles, Star, TrendingUp } from 'lucide-react'
import { Badge, Button, Card, Input, LoadingState, Select } from '../components/ui'
import { fetchPropertyTypes, fetchReferenceData } from '../utils/api'
import { DEFAULT_CITY, DEFAULT_COUNTRY, firstCityForCountry, getCityOptions, getCountryOptions } from '../utils/locations'

const featuredCards = [
  { city: 'Barcelona', title: 'Sunlit Loft in Eixample', price: '$248 night', rating: '4.93', theme: 'from-amber-200 via-orange-300 to-rose-300' },
  { city: 'Paris', title: 'Quiet Design Apartment', price: '$312 night', rating: '4.88', theme: 'from-rose-200 via-fuchsia-200 to-orange-200' },
  { city: 'Tunis', title: 'Sea View Escape', price: '$142 night', rating: '4.84', theme: 'from-cyan-200 via-sky-300 to-indigo-300' },
]

export default function LandingPage() {
  const [referenceData, setReferenceData] = useState(null)
  const [cities, setCities] = useState([])
  const [countries, setCountries] = useState([])
  const [propertyTypes, setPropertyTypes] = useState([])
  const [filters, setFilters] = useState({
    country: DEFAULT_COUNTRY,
    city: DEFAULT_CITY,
    propertyType: 'Apartment',
  })
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([fetchReferenceData(), fetchPropertyTypes()])
      .then(([reference, typeRows]) => {
        const countryRows = getCountryOptions(reference)
        setReferenceData(reference)
        setPropertyTypes(typeRows)
        setCountries(countryRows)
        setCities(getCityOptions(DEFAULT_COUNTRY, reference))
      })
      .finally(() => setLoading(false))
  }, [])

  if (loading) {
    return <LoadingState label="Preparing premium experience..." />
  }

  return (
    <div className="min-h-screen px-5 py-6 md:px-8 lg:px-10">
      <div className="mx-auto max-w-7xl">
        <header className="glass-panel rounded-full px-6 py-4 shadow-soft">
          <div className="flex flex-wrap items-center gap-4">
            <div className="flex items-center gap-3">
              <div className="flex h-12 w-12 items-center justify-center rounded-full bg-rose-500 text-white">
                <Sparkles className="h-5 w-5" />
              </div>
              <div>
                <p className="text-xs font-semibold uppercase tracking-[0.35em] text-rose-500">StaySense</p>
                <p className="text-sm text-slate-500">Airbnb-style pricing SaaS</p>
              </div>
            </div>

            <div className="mx-auto hidden min-w-[320px] max-w-xl flex-1 items-center gap-3 rounded-full border border-slate-200 bg-white px-5 py-3 shadow-sm lg:flex">
              <Search className="h-4 w-4 text-slate-400" />
              <span className="text-sm text-slate-500">Search cities, neighborhoods, and pricing insights</span>
            </div>

            <div className="ml-auto flex items-center gap-3">
              <Link to="/auth"><Button tone="secondary">Sign in</Button></Link>
              <Link to="/auth?mode=register"><Button tone="accent">Start hosting smarter</Button></Link>
            </div>
          </div>
        </header>

        <section className="mt-8 grid gap-6 xl:grid-cols-[1.05fr,0.95fr]">
          <div className="airbnb-hero overflow-hidden rounded-[40px] px-7 py-8 text-white shadow-soft md:px-10 md:py-10">
            <Badge tone="neutral">Airbnb-inspired pricing command center</Badge>
            <h1 className="mt-6 max-w-3xl font-display text-5xl leading-tight md:text-7xl">
              Price every stay with the confidence of a world-class host team.
            </h1>
            <p className="mt-5 max-w-2xl text-base text-white/85">
              Blend machine learning predictions, investor-grade dashboards, explainable pricing, and live market maps in one premium workspace.
            </p>

            <div className="mt-8 rounded-[32px] bg-white p-4 text-slate-950 shadow-soft">
              <div className="grid gap-4 md:grid-cols-[1fr,1fr,1fr,auto]">
                <Select
                  label="Country"
                  value={filters.country}
                  onChange={(event) => {
                    const nextCountry = event.target.value
                    const nextCities = getCityOptions(nextCountry, referenceData)
                    setCities(nextCities)
                    setFilters((current) => ({
                      ...current,
                      country: nextCountry,
                      city: firstCityForCountry(nextCountry, referenceData) || current.city,
                    }))
                  }}
                >
                  {countries.map((item) => (
                    <option key={item.value} value={item.value}>{item.label}</option>
                  ))}
                </Select>
                <Input
                  label="City"
                  list="landing-city-options"
                  value={filters.city}
                  onChange={(event) => setFilters((current) => ({ ...current, city: event.target.value }))}
                />
                <datalist id="landing-city-options">
                  {cities.map((item) => (
                    <option key={item.value} value={item.value} />
                  ))}
                </datalist>
                <Select
                  label="Property type"
                  value={filters.propertyType}
                  onChange={(event) => setFilters((current) => ({ ...current, propertyType: event.target.value }))}
                >
                  {propertyTypes.map((item) => (
                    <option key={item.value} value={item.value}>{item.label}</option>
                  ))}
                </Select>
                <div className="flex items-end">
                  <Link to="/auth?mode=register" className="w-full">
                    <Button tone="accent" className="w-full">Explore pricing</Button>
                  </Link>
                </div>
              </div>
            </div>

            <div className="mt-8 flex flex-wrap gap-6 text-sm text-white/80">
              <div className="flex items-center gap-2"><TrendingUp className="h-4 w-4" /> Dynamic pricing</div>
              <div className="flex items-center gap-2"><MapPinned className="h-4 w-4" /> Market maps</div>
              <div className="flex items-center gap-2"><Heart className="h-4 w-4" /> Airbnb-grade UX</div>
            </div>
          </div>

          <div className="grid gap-5 md:grid-cols-2">
            <Card className="md:col-span-2">
              <p className="text-xs font-semibold uppercase tracking-[0.3em] text-rose-500">Featured portfolio view</p>
              <div className="mt-5 grid gap-4 md:grid-cols-3">
                {featuredCards.map((item) => (
                  <div key={item.title} className="overflow-hidden rounded-[28px] border border-slate-200">
                    <div className={`listing-image h-44 bg-gradient-to-br ${item.theme} p-4 text-white`}>
                      <div className="flex items-center justify-between">
                        <Badge tone="neutral">{item.city}</Badge>
                        <Heart className="h-4 w-4" />
                      </div>
                      <div className="mt-20">
                        <p className="text-lg font-semibold">{item.title}</p>
                      </div>
                    </div>
                    <div className="p-4">
                      <div className="flex items-center justify-between">
                        <p className="font-semibold text-slate-900">{item.price}</p>
                        <div className="flex items-center gap-1 text-sm text-slate-600">
                          <Star className="h-4 w-4 fill-amber-300 text-amber-300" />
                          {item.rating}
                        </div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </Card>

            <Card>
              <p className="text-xs font-semibold uppercase tracking-[0.3em] text-rose-500">Host mode</p>
              <h2 className="mt-4 text-2xl font-semibold text-slate-950">$8.4k projected revenue</h2>
              <p className="mt-2 text-sm text-slate-500">Confidence intervals, occupancy-aware revenue, and automated pricing bands.</p>
            </Card>
            <Card>
              <p className="text-xs font-semibold uppercase tracking-[0.3em] text-rose-500">Investor mode</p>
              <h2 className="mt-4 text-2xl font-semibold text-slate-950">89.2 ROI score</h2>
              <p className="mt-2 text-sm text-slate-500">Compare zones, monitor demand, and spot underpriced neighborhoods from the map.</p>
            </Card>
          </div>
        </section>

        <section className="mt-10 grid gap-5 md:grid-cols-3">
          <Card>
            <p className="text-xs font-semibold uppercase tracking-[0.3em] text-rose-500">Explainable AI</p>
            <p className="mt-4 text-xl font-semibold text-slate-950">Know why your ADR moves, not just where it lands.</p>
          </Card>
          <Card>
            <p className="text-xs font-semibold uppercase tracking-[0.3em] text-rose-500">What-if simulator</p>
            <p className="mt-4 text-xl font-semibold text-slate-950">Test guests, amenities, and seasonality in real time.</p>
          </Card>
          <Card>
            <p className="text-xs font-semibold uppercase tracking-[0.3em] text-rose-500">Smart assistant</p>
            <p className="mt-4 text-xl font-semibold text-slate-950">Ask how to increase revenue and get model-backed guidance.</p>
          </Card>
        </section>

        <div className="mt-10 flex justify-end">
          <Link to="/auth?mode=register" className="inline-flex items-center gap-2 text-sm font-semibold text-rose-500">
            Launch your workspace <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </div>
    </div>
  )
}
