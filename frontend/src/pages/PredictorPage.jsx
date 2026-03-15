import { useState } from 'react'
import {
  Sparkles, TrendingUp, TrendingDown, Minus,
  ChevronRight, RefreshCw,
} from 'lucide-react'
import { Card, SectionTitle, Spinner, ErrorState, Badge } from '../components/ui'
import { predictPrice } from '../utils/api'
import { clsx } from 'clsx'

const CITIES = [
  'New York','London','Paris','Amsterdam','Barcelona',
  'Berlin','Tokyo','Sydney','Toronto','Los Angeles',
]
const ROOM_TYPES = [
  { value: 'Entire home/apt', label: 'Entire Home / Apt' },
  { value: 'Private room',    label: 'Private Room' },
  { value: 'Shared room',     label: 'Shared Room' },
  { value: 'Hotel room',      label: 'Hotel Room' },
]

const positionConfig = {
  below_market: { label: 'Below Market', color: 'green', Icon: TrendingDown },
  at_market:    { label: 'At Market',    color: 'amber', Icon: Minus },
  above_market: { label: 'Above Market', color: 'red',   Icon: TrendingUp },
}

function FormField({ label, children }) {
  return (
    <div className="flex flex-col gap-1.5">
      <label className="text-xs font-medium text-muted uppercase tracking-wider">
        {label}
      </label>
      {children}
    </div>
  )
}

function FieldInput({ type = 'number', ...props }) {
  return (
    <input
      type={type}
      className="border border-slate-200 rounded-lg px-3 py-2.5 text-sm text-slate bg-white
                 focus:outline-none focus:ring-2 focus:ring-coral/30 focus:border-coral
                 transition-colors w-full"
      {...props}
    />
  )
}

function FieldSelect({ options, ...props }) {
  return (
    <select
      className="border border-slate-200 rounded-lg px-3 py-2.5 text-sm text-slate bg-white
                 focus:outline-none focus:ring-2 focus:ring-coral/30 focus:border-coral
                 transition-colors w-full cursor-pointer"
      {...props}
    >
      {options.map((opt) => (
        <option key={opt.value ?? opt} value={opt.value ?? opt}>
          {opt.label ?? opt}
        </option>
      ))}
    </select>
  )
}

export default function PredictorPage() {
  const [form, setForm] = useState({
    city: 'New York',
    room_type: 'Entire home/apt',
    bedrooms: 1,
    bathrooms: 1,
    accommodates: 2,
    review_score: 4.5,
    number_of_reviews: 20,
    availability_365: 200,
  })
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError]   = useState(null)

  const set = (key) => (e) =>
    setForm((f) => ({ ...f, [key]: e.target ? e.target.value : e }))

  const handleSubmit = async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await predictPrice({
        ...form,
        bedrooms:          Number(form.bedrooms),
        bathrooms:         Number(form.bathrooms),
        accommodates:      Number(form.accommodates),
        review_score:      Number(form.review_score),
        number_of_reviews: Number(form.number_of_reviews),
        availability_365:  Number(form.availability_365),
      })
      setResult(res)
    } catch (err) {
      setError(err?.response?.data?.detail || err.message)
    } finally {
      setLoading(false)
    }
  }

  const pos = result ? positionConfig[result.market_position] : null

  return (
    <div className="animate-fade-in">
      <SectionTitle sub="Enter listing details to get an AI-powered nightly price recommendation">
        Price Predictor
      </SectionTitle>

      <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">
        {/* Form */}
        <Card className="lg:col-span-3">
          <h3 className="font-display text-lg font-semibold text-slate mb-5">
            Listing Details
          </h3>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <FormField label="City">
              <FieldSelect
                value={form.city}
                onChange={set('city')}
                options={CITIES}
              />
            </FormField>

            <FormField label="Room Type">
              <FieldSelect
                value={form.room_type}
                onChange={set('room_type')}
                options={ROOM_TYPES}
              />
            </FormField>

            <FormField label="Bedrooms">
              <FieldInput
                min={0} max={20} step={0.5}
                value={form.bedrooms}
                onChange={set('bedrooms')}
              />
            </FormField>

            <FormField label="Bathrooms">
              <FieldInput
                min={0} max={10} step={0.5}
                value={form.bathrooms}
                onChange={set('bathrooms')}
              />
            </FormField>

            <FormField label="Accommodates">
              <FieldInput
                min={1} max={20}
                value={form.accommodates}
                onChange={set('accommodates')}
              />
            </FormField>

            <FormField label="Review Score (0–5)">
              <FieldInput
                min={0} max={5} step={0.1}
                value={form.review_score}
                onChange={set('review_score')}
              />
            </FormField>

            <FormField label="Number of Reviews">
              <FieldInput
                min={0}
                value={form.number_of_reviews}
                onChange={set('number_of_reviews')}
              />
            </FormField>

            <FormField label="Availability (days/year)">
              <FieldInput
                min={0} max={365}
                value={form.availability_365}
                onChange={set('availability_365')}
              />
            </FormField>
          </div>

          <button
            onClick={handleSubmit}
            disabled={loading}
            className="mt-6 w-full flex items-center justify-center gap-2 bg-coral text-white
                       font-medium py-3 rounded-xl hover:bg-coral-dark active:scale-[0.98]
                       transition-all duration-150 shadow-glow disabled:opacity-60 disabled:cursor-not-allowed"
          >
            {loading ? (
              <>
                <Spinner size={16} className="text-white" />
                Predicting…
              </>
            ) : (
              <>
                <Sparkles size={16} />
                Predict Price
                <ChevronRight size={16} />
              </>
            )}
          </button>

          {error && <ErrorState message={error} />}
        </Card>

        {/* Result Panel */}
        <div className="lg:col-span-2 flex flex-col gap-4">
          {result ? (
            <>
              {/* Main price card */}
              <Card className="border-coral/20 bg-gradient-to-br from-white to-coral/5 animate-fade-up">
                <div className="flex items-center justify-between mb-4">
                  <p className="text-xs font-medium text-muted uppercase tracking-wider">
                    Recommended Price
                  </p>
                  <button
                    onClick={handleSubmit}
                    className="text-muted hover:text-coral transition-colors"
                  >
                    <RefreshCw size={14} />
                  </button>
                </div>

                <p className="font-display text-5xl font-bold text-coral mb-1">
                  ${result.predicted_price_usd.toFixed(0)}
                  <span className="text-lg font-normal text-muted ml-1">USD/night</span>
                </p>

                {result.currency !== 'USD' && (
                  <p className="text-sm text-muted">
                    ≈{' '}
                    <span className="font-mono font-medium text-slate">
                      {result.predicted_price_local.toFixed(0)} {result.currency}
                    </span>
                  </p>
                )}

                <div className="mt-4 pt-4 border-t border-slate-100">
                  <div className="flex items-center justify-between text-sm">
                    <span className="text-muted">Confidence Range</span>
                    <span className="font-mono text-slate">
                      ${result.confidence_interval.low.toFixed(0)} –{' '}
                      ${result.confidence_interval.high.toFixed(0)}
                    </span>
                  </div>
                </div>
              </Card>

              {/* Market position */}
              <Card className="animate-fade-up delay-100">
                <p className="text-xs font-medium text-muted uppercase tracking-wider mb-3">
                  Market Position
                </p>
                {pos && (
                  <div className="flex items-center gap-3">
                    <div className={clsx(
                      'w-10 h-10 rounded-xl flex items-center justify-center',
                      pos.color === 'green' && 'bg-emerald-100',
                      pos.color === 'amber' && 'bg-amber-100',
                      pos.color === 'red'   && 'bg-rose-100',
                    )}>
                      <pos.Icon
                        size={18}
                        className={clsx(
                          pos.color === 'green' && 'text-emerald-600',
                          pos.color === 'amber' && 'text-amber-600',
                          pos.color === 'red'   && 'text-rose-600',
                        )}
                      />
                    </div>
                    <div>
                      <p className="font-semibold text-slate">{pos.label}</p>
                      <p className="text-xs text-muted">
                        Market avg: ${result.similar_listings_avg.toFixed(0)}/night
                      </p>
                    </div>
                  </div>
                )}
              </Card>

              {/* Summary */}
              <Card className="animate-fade-up delay-200">
                <p className="text-xs font-medium text-muted uppercase tracking-wider mb-3">
                  Summary
                </p>
                <ul className="space-y-2 text-sm">
                  {[
                    ['City',       result.city],
                    ['Room Type',  result.room_type],
                    ['Currency',   result.currency],
                  ].map(([k, v]) => (
                    <li key={k} className="flex justify-between">
                      <span className="text-muted">{k}</span>
                      <span className="font-medium text-slate">{v}</span>
                    </li>
                  ))}
                </ul>
              </Card>
            </>
          ) : (
            <Card className="flex flex-col items-center justify-center py-16 text-center border-dashed">
              <div className="w-14 h-14 rounded-2xl bg-coral/10 flex items-center justify-center mb-3">
                <Sparkles size={24} className="text-coral" />
              </div>
              <p className="font-medium text-slate mb-1">No prediction yet</p>
              <p className="text-sm text-muted">
                Fill in the listing details and click <strong>Predict Price</strong>
              </p>
            </Card>
          )}
        </div>
      </div>
    </div>
  )
}
