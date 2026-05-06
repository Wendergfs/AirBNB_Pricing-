import { Suspense, lazy } from 'react'
import { BrowserRouter, Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { AuthProvider } from './context/AuthContext'
import { useAuth } from './context/useAuth'
import Sidebar from './components/layout/Sidebar'
import WorkspaceHeader from './components/layout/WorkspaceHeader'
import { LoadingState } from './components/ui'

const LandingPage = lazy(() => import('./pages/LandingPage'))
const AuthPage = lazy(() => import('./pages/AuthPage'))
const DashboardPage = lazy(() => import('./pages/DashboardPage'))
const HostPage = lazy(() => import('./pages/HostPage'))
const InvestorPage = lazy(() => import('./pages/InvestorPage'))
const AssistantPage = lazy(() => import('./pages/AssistantPage'))
const AdminPage = lazy(() => import('./pages/AdminPage'))
const ProfilePage = lazy(() => import('./pages/ProfilePage'))

function RequireAuth({ children }) {
  const { user, loading } = useAuth()
  const location = useLocation()
  if (loading) return <LoadingState />
  if (!user) return <Navigate to="/auth" replace state={{ from: location }} />
  return children
}

function RequireRole({ roles, children }) {
  const { user } = useAuth()
  if (!roles.includes(user?.role)) return <Navigate to="/dashboard" replace />
  return children
}

function Shell({ children }) {
  return (
    <div className="min-h-screen">
      <WorkspaceHeader />
      <div className="mx-auto flex max-w-[1600px]">
        <Sidebar />
        <main className="min-w-0 flex-1 px-5 py-6 md:px-8 lg:px-10">{children}</main>
      </div>
    </div>
  )
}

function AppRoutes() {
  return (
    <Suspense fallback={<LoadingState />}>
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/auth" element={<AuthPage />} />
        <Route path="/dashboard" element={<RequireAuth><Shell><DashboardPage /></Shell></RequireAuth>} />
        <Route path="/host" element={<RequireAuth><RequireRole roles={['host', 'admin']}><Shell><HostPage /></Shell></RequireRole></RequireAuth>} />
        <Route path="/investor" element={<RequireAuth><RequireRole roles={['investor', 'admin']}><Shell><InvestorPage /></Shell></RequireRole></RequireAuth>} />
        <Route path="/assistant" element={<RequireAuth><Shell><AssistantPage /></Shell></RequireAuth>} />
        <Route path="/profile" element={<RequireAuth><Shell><ProfilePage /></Shell></RequireAuth>} />
        <Route path="/admin" element={<RequireAuth><RequireRole roles={['admin']}><Shell><AdminPage /></Shell></RequireRole></RequireAuth>} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Suspense>
  )
}

export default function App() {
  return (
    <BrowserRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </BrowserRouter>
  )
}
