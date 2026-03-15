import axios from 'axios'

const api = axios.create({
  baseURL: '/api/v1',
  timeout: 15000,
  headers: { 'Content-Type': 'application/json' },
})

export const loginUser     = d  => api.post('/auth/login', d).then(r => r.data)
export const registerUser  = d  => api.post('/auth/register', d).then(r => r.data)
export const getMe         = () => api.get('/auth/me').then(r => r.data)

export const predictPrice       = d    => api.post('/predict/', d).then(r => r.data)
export const fetchCities        = ()   => api.get('/predict/cities').then(r => r.data)
export const fetchRoomTypes     = ()   => api.get('/predict/room-types').then(r => r.data)

export const fetchMarketOverview     = ()    => api.get('/analytics/overview').then(r => r.data)
export const fetchCityStats          = ()    => api.get('/analytics/city-stats').then(r => r.data)
export const fetchPriceTrends        = city  => api.get('/analytics/price-trends', { params: city ? { city } : {} }).then(r => r.data)
export const fetchNeighbourhoods     = city  => api.get('/analytics/neighbourhoods', { params: { city } }).then(r => r.data)
export const fetchRevenueProjections = occ   => api.get('/analytics/revenue-projections', { params: { occupancy_rate: occ } }).then(r => r.data)
export const fetchPriceGap           = ()    => api.get('/analytics/price-gap').then(r => r.data)

export const predictTunisia          = d     => api.post('/tunisia/predict', d).then(r => r.data)
export const fetchTunisiaOverview    = ()    => api.get('/tunisia/market-overview').then(r => r.data)
export const fetchTunisiaSeasons     = ()    => api.get('/tunisia/season-analysis').then(r => r.data)
export const fetchTunisiaAmenities   = ()    => api.get('/tunisia/amenity-impact').then(r => r.data)

export const sendChatMessage         = d     => api.post('/chat/message', d).then(r => r.data)
export const fetchChatSuggestions    = ()    => api.get('/chat/suggestions').then(r => r.data)
export const clearChatSession        = sid   => api.delete(`/chat/session/${sid}`)

export const fetchListings  = p  => api.get('/listings/', { params: p }).then(r => r.data)
export const createListing  = d  => api.post('/listings/', d).then(r => r.data)
export const deleteListing  = id => api.delete(`/listings/${id}`)

export const fetchAdminStats = ()       => api.get('/admin/stats').then(r => r.data)
export const fetchAdminUsers = ()       => api.get('/admin/users').then(r => r.data)
export const updateAdminUser = (id, d)  => api.patch(`/admin/users/${id}`, d).then(r => r.data)
export const deleteAdminUser = id       => api.delete(`/admin/users/${id}`)
export const fetchPredLogs   = params   => api.get('/admin/prediction-logs', { params }).then(r => r.data)

export default api
