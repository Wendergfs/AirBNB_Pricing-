import { BrowserRouter, Routes, Route, Navigate, useLocation } from 'react-router-dom'
import { AuthProvider, useAuth } from './context/AuthContext'
import Sidebar        from './components/layout/Sidebar'
import OverviewPage   from './pages/OverviewPage'
import PredictorPage  from './pages/PredictorPage'
import TrendsPage     from './pages/TrendsPage'
import PriceGapPage   from './pages/PriceGapPage'
import RevenuePage    from './pages/RevenuePage'
import GeographicPage from './pages/GeographicPage'
import ListingsPage   from './pages/ListingsPage'
import TunisiaPage    from './pages/TunisiaPage'
import ChatbotPage    from './pages/ChatbotPage'
import AdminPage      from './pages/AdminPage'
import ProfilePage    from './pages/ProfilePage'
import AuthPage       from './pages/AuthPage'
import './styles/index.css'

function RequireAuth({ children }) {
  const { user, loading } = useAuth()
  const location = useLocation()
  if (loading) return (
    <div className="min-h-screen bg-cream flex items-center justify-center">
      <div className="flex flex-col items-center gap-3">
        <div className="w-10 h-10 rounded-xl bg-coral animate-pulse" />
        <p className="text-sm text-muted">Loading…</p>
      </div>
    </div>
  )
  if (!user) return <Navigate to="/auth" state={{ from: location }} replace />
  return children
}

function RequireAdmin({ children }) {
  const { user } = useAuth()
  if (user?.role !== 'admin') return <Navigate to="/" replace />
  return children
}

function Shell({ children }) {
  return (
    <div className="flex min-h-screen bg-cream">
      <Sidebar />
      <main className="ml-64 flex-1 p-8">
        <div className="max-w-6xl">{children}</div>
      </main>
    </div>
  )
}

function Wrap({ children }) {
  return <RequireAuth><Shell>{children}</Shell></RequireAuth>
}

function AppRoutes() {
  return (
    <Routes>
      <Route path="/auth"       element={<AuthPage />} />
      <Route path="/"           element={<Wrap><OverviewPage /></Wrap>} />
      <Route path="/predict"    element={<Wrap><PredictorPage /></Wrap>} />
      <Route path="/trends"     element={<Wrap><TrendsPage /></Wrap>} />
      <Route path="/price-gap"  element={<Wrap><PriceGapPage /></Wrap>} />
      <Route path="/revenue"    element={<Wrap><RevenuePage /></Wrap>} />
      <Route path="/geographic" element={<Wrap><GeographicPage /></Wrap>} />
      <Route path="/listings"   element={<Wrap><ListingsPage /></Wrap>} />
      <Route path="/tunisia"    element={<Wrap><TunisiaPage /></Wrap>} />
      <Route path="/chat"       element={<Wrap><ChatbotPage /></Wrap>} />
      <Route path="/profile"    element={<Wrap><ProfilePage /></Wrap>} />
      <Route path="/admin"      element={
        <RequireAuth>
          <RequireAdmin>
            <Shell><AdminPage /></Shell>
          </RequireAdmin>
        </RequireAuth>
      } />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </BrowserRouter>
  )
}
