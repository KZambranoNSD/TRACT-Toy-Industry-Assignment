import { Navigate, Route, Routes } from 'react-router-dom'
import AuthProvider from './auth/AuthProvider'
import RequireAuth from './auth/RequireAuth'
import Layout from './components/Layout'
import AffectedToysPage from './pages/AffectedToysPage'
import LoginPage from './pages/LoginPage'
import SummaryPage from './pages/SummaryPage'
import SuppliersPage from './pages/SuppliersPage'
import ToyDetailPage from './pages/ToyDetailPage'
import ToysPage from './pages/ToysPage'

export default function App() {
  return (
    <AuthProvider>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route element={<RequireAuth />}>
          <Route element={<Layout />}>
            <Route path="/toys" element={<ToysPage />} />
            <Route path="/toys/:id" element={<ToyDetailPage />} />
            <Route path="/suppliers" element={<SuppliersPage />} />
            <Route path="/affected-toys" element={<AffectedToysPage />} />
            <Route path="/summary" element={<SummaryPage />} />
          </Route>
        </Route>
        <Route path="*" element={<Navigate to="/toys" replace />} />
      </Routes>
    </AuthProvider>
  )
}
