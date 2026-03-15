import { useState } from 'react'
import { Plus, Trash2, RefreshCw, Star } from 'lucide-react'
import {
  Card, SectionTitle, LoadingState, ErrorState, Badge, Select,
} from '../components/ui'
import { useAsync } from '../hooks/useAsync'
import { fetchListings, createListing, deleteListing } from '../utils/api'

const CITIES = [
  'All','New York','London','Paris','Amsterdam','Barcelona',
  'Berlin','Tokyo','Sydney','Toronto','Los Angeles',
]

const SAMPLE = {
  city: 'Paris',
  neighbourhood: 'Marais',
  room_type: 'Entire home/apt',
  property_type: 'Apartment',
  bedrooms: 2,
  bathrooms: 1,
  accommodates: 4,
  review_score: 4.7,
  number_of_reviews: 45,
  availability_365: 200,
  actual_price: 130.0,
  currency: 'EUR',
}

export default function ListingsPage() {
  const [cityFilter, setCityFilter] = useState('All')
  const [adding, setAdding]         = useState(false)
  const [form, setForm]             = useState(SAMPLE)

  const { data, loading, error, refetch } = useAsync(
    () => fetchListings(cityFilter !== 'All' ? { city: cityFilter } : {}),
    [cityFilter]
  )

  const handleAdd = async () => {
    setAdding(true)
    try {
      await createListing({
        ...form,
        bedrooms:          Number(form.bedrooms),
        bathrooms:         Number(form.bathrooms),
        accommodates:      Number(form.accommodates),
        review_score:      Number(form.review_score),
        number_of_reviews: Number(form.number_of_reviews),
        availability_365:  Number(form.availability_365),
        actual_price:      Number(form.actual_price),
      })
      refetch()
    } finally {
      setAdding(false)
    }
  }

  const handleDelete = async (id) => {
    await deleteListing(id)
    refetch()
  }

  if (loading) return <LoadingState text="Loading listings…" />
  if (error)   return <ErrorState message={error} />

  return (
    <div className="animate-fade-in">
      <SectionTitle sub="Manage stored listings — each gets an AI-predicted price automatically">
        Listings
      </SectionTitle>

      {/* Quick-add sample */}
      <Card className="mb-6 border-coral/20 bg-coral/5">
        <div className="flex items-center justify-between mb-3">
          <p className="text-sm font-semibold text-slate">Add Sample Listing</p>
          <button
            onClick={handleAdd}
            disabled={adding}
            className="flex items-center gap-2 px-4 py-2 bg-coral text-white text-sm
                       font-medium rounded-xl hover:bg-coral-dark transition-all"
          >
            <Plus size={14} />
            {adding ? 'Adding…' : 'Add Listing'}
          </button>
        </div>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs text-muted">
          {[
            ['City', form.city],
            ['Room', form.room_type],
            ['Bedrooms', form.bedrooms],
            ['Price', `$${form.actual_price}`],
          ].map(([k, v]) => (
            <div key={k}>
              <span className="uppercase tracking-wide font-medium">{k}: </span>
              <span className="text-slate">{v}</span>
            </div>
          ))}
        </div>
      </Card>

      {/* Filter + refresh */}
      <div className="flex items-center justify-between mb-4">
        <Select
          label="Filter by City"
          value={cityFilter}
          onChange={setCityFilter}
          options={CITIES}
        />
        <button
          onClick={refetch}
          className="mt-5 flex items-center gap-1.5 text-sm text-muted hover:text-coral transition-colors"
        >
          <RefreshCw size={14} />
          Refresh
        </button>
      </div>

      {/* Listings table */}
      {data.length === 0 ? (
        <Card className="text-center py-12 text-muted border-dashed">
          <p className="text-sm">No listings yet. Add one above!</p>
        </Card>
      ) : (
        <Card>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-slate-100">
                  {['ID','City','Neighbourhood','Room Type','Beds','Actual $','AI Price','Rating','Actions'].map(
                    (h) => (
                      <th key={h} className="text-left py-2 px-3 text-xs font-medium text-muted uppercase tracking-wider">
                        {h}
                      </th>
                    )
                  )}
                </tr>
              </thead>
              <tbody>
                {data.map((l) => {
                  const gap = l.predicted_price
                    ? ((l.predicted_price - l.actual_price) / l.actual_price) * 100
                    : 0
                  return (
                    <tr
                      key={l.id}
                      className="border-b border-slate-50 hover:bg-cream/50 transition-colors"
                    >
                      <td className="py-3 px-3 font-mono text-xs text-muted">{l.id}</td>
                      <td className="py-3 px-3 font-medium text-slate">{l.city}</td>
                      <td className="py-3 px-3 text-muted">{l.neighbourhood || '—'}</td>
                      <td className="py-3 px-3">
                        <Badge variant="coral">{l.room_type}</Badge>
                      </td>
                      <td className="py-3 px-3 text-center">{l.bedrooms}</td>
                      <td className="py-3 px-3 font-mono font-medium text-slate">
                        ${l.actual_price}
                      </td>
                      <td className="py-3 px-3">
                        {l.predicted_price ? (
                          <span className="flex items-center gap-1.5">
                            <span className="font-mono font-medium text-coral">
                              ${l.predicted_price.toFixed(0)}
                            </span>
                            <Badge variant={gap > 5 ? 'green' : gap < -5 ? 'red' : 'default'}>
                              {gap > 0 ? '+' : ''}{gap.toFixed(0)}%
                            </Badge>
                          </span>
                        ) : '—'}
                      </td>
                      <td className="py-3 px-3">
                        <span className="flex items-center gap-1">
                          <Star size={11} className="text-amber-400 fill-amber-400" />
                          {l.review_score}
                        </span>
                      </td>
                      <td className="py-3 px-3">
                        <button
                          onClick={() => handleDelete(l.id)}
                          className="text-muted hover:text-rose-500 transition-colors"
                        >
                          <Trash2 size={14} />
                        </button>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
          <p className="text-xs text-muted mt-3 text-right">
            {data.length} listing{data.length !== 1 ? 's' : ''} shown
          </p>
        </Card>
      )}
    </div>
  )
}
