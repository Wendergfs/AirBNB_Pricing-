import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, BarChart3, Brain, Building2, MapPin, ShieldCheck, Sparkles, TrendingUp } from 'lucide-react'
import { fetchPropertyTypes, fetchReferenceData } from '../utils/api'
import { DEFAULT_CITY, DEFAULT_COUNTRY, firstCityForCountry, getCityOptions, getCountryOptions } from '../utils/locations'

const FEATURES = [
  { icon: Brain, title: 'AI Investor Assistant', desc: 'Ask about ROI, risk, demand, pricing, and uploaded property images.' },
  { icon: BarChart3, title: 'Clear Dashboards', desc: 'Track ADR, occupancy, revenue, demand, and opportunities with richer cards and charts.' },
  { icon: MapPin, title: 'Smarter Maps', desc: 'Rank neighborhoods by score, revenue potential, occupancy, and pricing signals.' },
]

export default function LandingPage() {
  const [referenceData, setReferenceData] = useState(null)
  const [cities, setCities] = useState([])
  const [countries, setCountries] = useState([])
  const [propertyTypes, setPropertyTypes] = useState([])
  const [filters, setFilters] = useState({ country: DEFAULT_COUNTRY, city: DEFAULT_CITY, propertyType: 'Apartment' })
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([fetchReferenceData(), fetchPropertyTypes()])
      .then(([reference, typeRows]) => {
        setReferenceData(reference)
        setPropertyTypes(typeRows)
        setCountries(getCountryOptions(reference))
        setCities(getCityOptions(DEFAULT_COUNTRY, reference))
      })
      .finally(() => setLoading(false))
  }, [])

  return (
    <div className="min-h-screen overflow-hidden text-slate-950">
      <nav className="fixed left-0 right-0 top-5 z-40 px-4">
        <div className="mx-auto flex max-w-[1420px] items-center gap-4 rounded-full border border-slate-200 bg-white/90 px-5 py-3 shadow-soft backdrop-blur-2xl">
          <Link to="/" className="flex items-center gap-3">
            <span className="flex h-10 w-10 items-center justify-center rounded-2xl bg-rose-600 text-white shadow-lg shadow-rose-600/20">
              <Sparkles className="h-5 w-5" />
            </span>
            <span className="font-semibold tracking-wide">Staylytics AI</span>
          </Link>
          <div className="ml-6 hidden items-center gap-6 text-sm text-slate-600 md:flex">
            <a href="#intelligence" className="transition hover:text-slate-950">Intelligence</a>
            <a href="#modes" className="transition hover:text-slate-950">Workspaces</a>
            <a href="#trust" className="transition hover:text-slate-950">Trust</a>
          </div>
          <div className="ml-auto flex items-center gap-2">
            <Link to="/auth" className="rounded-full border border-slate-200 px-4 py-2 text-sm font-semibold text-slate-700 transition hover:bg-slate-50">Sign in</Link>
            <Link to="/auth?mode=register" className="rounded-full bg-rose-600 px-5 py-2 text-sm font-semibold text-white shadow-lg shadow-rose-600/20 transition hover:bg-rose-700">Get started</Link>
          </div>
        </div>
      </nav>

      <section className="relative mx-auto grid min-h-screen max-w-[1420px] grid-cols-1 items-center gap-10 px-5 pb-20 pt-32 lg:grid-cols-[1.05fr,0.95fr]">
        <div>
          <div className="inline-flex items-center gap-2 rounded-full border border-rose-200 bg-rose-50 px-4 py-2 text-xs font-semibold uppercase tracking-[0.22em] text-rose-600">
            <span className="h-2 w-2 rounded-full bg-rose-600" />
            Airbnb Market Intelligence
          </div>
          <h1 className="mt-7 max-w-4xl font-display text-5xl leading-[1.02] text-slate-950 md:text-7xl">
            Staylytics AI
            <span className="block text-rose-600">for smarter Airbnb decisions.</span>
          </h1>
          <p className="mt-6 max-w-2xl text-lg leading-8 text-slate-600">
            A lighter, premium AI platform for hosts, investors, and admins. Upload listing images, generate demo properties,
            inspect maps, and ask the assistant for investment-focused analysis.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link to="/auth?mode=register" className="inline-flex items-center gap-2 rounded-full bg-rose-600 px-6 py-3 text-sm font-bold text-white shadow-xl shadow-rose-600/20 transition hover:-translate-y-0.5 hover:bg-rose-700">
              Launch workspace <ArrowRight className="h-4 w-4" />
            </Link>
            <Link to="/auth" className="inline-flex items-center gap-2 rounded-full border border-slate-200 bg-white px-6 py-3 text-sm font-bold text-slate-800 transition hover:bg-slate-50">
              Sign in
            </Link>
          </div>

          <div className="mt-10 rounded-[30px] border border-slate-200 bg-white/90 p-4 shadow-soft backdrop-blur-xl">
            <p className="mb-3 text-xs font-semibold uppercase tracking-[0.25em] text-rose-600">Explore a market</p>
            <div className="grid gap-3 md:grid-cols-[1fr,1fr,1fr,auto]">
              <select
                className="rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm text-slate-900 outline-none"
                value={filters.country}
                disabled={loading}
                onChange={(event) => {
                  const nextCountry = event.target.value
                  setCities(getCityOptions(nextCountry, referenceData))
                  setFilters((current) => ({ ...current, country: nextCountry, city: firstCityForCountry(nextCountry, referenceData) || current.city }))
                }}
              >
                {countries.map((item) => <option key={item.value} value={item.value}>{item.label}</option>)}
              </select>
              <input className="rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm text-slate-900 outline-none" list="hero-cities" value={filters.city} placeholder="City" onChange={(event) => setFilters((current) => ({ ...current, city: event.target.value }))} />
              <datalist id="hero-cities">{cities.map((item) => <option key={item.value} value={item.value} />)}</datalist>
              <select className="rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm text-slate-900 outline-none" value={filters.propertyType} onChange={(event) => setFilters((current) => ({ ...current, propertyType: event.target.value }))}>
                {propertyTypes.map((item) => <option key={item.value} value={item.value}>{item.label}</option>)}
              </select>
              <Link to="/auth?mode=register" className="inline-flex items-center justify-center rounded-2xl bg-slate-950 px-5 py-3 text-sm font-bold text-white">Analyze</Link>
            </div>
          </div>
        </div>

        <div className="relative">
          <div className="rounded-[38px] border border-slate-200 bg-white/92 p-6 shadow-soft backdrop-blur-xl">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-xs font-semibold uppercase tracking-[0.24em] text-emerald-600">Live advisor</p>
                <h2 className="mt-2 text-2xl font-bold text-slate-950">AI Investor Assistant</h2>
              </div>
              <span className="rounded-full bg-rose-50 px-3 py-1 text-xs font-semibold text-rose-600">Image-ready</span>
            </div>
            <div className="mt-8 grid gap-4 sm:grid-cols-2">
              {[
                ['ROI Score', '8.4', 'Lisbon outperforming'],
                ['Risk Level', 'Medium', 'Regulation watch'],
                ['Map Signals', '5 zones', 'Ranked by opportunity'],
                ['Listings', 'Auto seed', 'Demo portfolio in one click'],
              ].map(([label, value, helper]) => (
                <div key={label} className="rounded-[26px] border border-slate-200 bg-slate-50 p-5">
                  <p className="text-xs uppercase tracking-[0.2em] text-slate-400">{label}</p>
                  <p className="mt-3 text-3xl font-bold text-slate-950">{value}</p>
                  <p className="mt-1 text-sm text-slate-500">{helper}</p>
                </div>
              ))}
            </div>
            <div className="mt-5 rounded-[26px] bg-rose-50 p-5 text-sm leading-6 text-slate-700">
              "Upload a property photo and I can evaluate guest appeal, visible investment risks, and pricing implications."
            </div>
          </div>
        </div>
      </section>

      <section id="intelligence" className="mx-auto max-w-[1160px] px-5 py-20">
        <div className="text-center">
          <p className="text-xs font-bold uppercase tracking-[0.3em] text-rose-600">What changed</p>
          <h2 className="mx-auto mt-3 max-w-3xl font-display text-4xl text-slate-950">A clearer product with real image and listing workflows.</h2>
        </div>
        <div className="mt-10 grid gap-5 md:grid-cols-3">
          {FEATURES.map(({ icon: Icon, title, desc }) => (
            <div key={title} className="rounded-[30px] border border-slate-200 bg-white/90 p-7 shadow-soft backdrop-blur-xl">
              <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-rose-600 text-white">
                <Icon className="h-6 w-6" />
              </div>
              <h3 className="mt-6 text-xl font-bold text-slate-950">{title}</h3>
              <p className="mt-3 text-sm leading-6 text-slate-600">{desc}</p>
            </div>
          ))}
        </div>
      </section>

      <section id="modes" className="mx-auto max-w-[1160px] px-5 py-16">
        <div className="grid gap-5 lg:grid-cols-2">
          {[
            { icon: Building2, title: 'Host Studio', items: ['Auto-generate demo listings', 'Upload property images', 'Run pricing simulations', 'View improved market maps'] },
            { icon: ShieldCheck, title: 'Admin Command Center', items: ['Global market supervision', 'AI monitoring', 'User governance', 'Risk and alert intelligence'] },
          ].map(({ icon: Icon, title, items }) => (
            <div key={title} className="rounded-[34px] border border-slate-200 bg-white/90 p-8 shadow-soft">
              <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-slate-950 text-white">
                <Icon className="h-6 w-6" />
              </div>
              <h3 className="mt-6 text-2xl font-bold text-slate-950">{title}</h3>
              <ul className="mt-6 space-y-3 text-sm text-slate-600">
                {items.map((item) => <li key={item} className="flex items-center gap-3"><span className="h-2 w-2 rounded-full bg-rose-600" />{item}</li>)}
              </ul>
            </div>
          ))}
        </div>
      </section>

      <section id="trust" className="mx-auto max-w-[1160px] px-5 py-20">
        <div className="rounded-[40px] border border-slate-200 bg-white/92 p-8 text-center shadow-soft backdrop-blur-xl md:p-12">
          <TrendingUp className="mx-auto h-10 w-10 text-rose-600" />
          <h2 className="mx-auto mt-6 max-w-2xl font-display text-4xl text-slate-950">Airbnb intelligence that feels clear, useful, and operational.</h2>
          <p className="mx-auto mt-4 max-w-2xl text-slate-600">Less visual noise, more actions: listings, images, maps, dashboard metrics, and better assistant grounding.</p>
        </div>
      </section>
    </div>
  )
}
