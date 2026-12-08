import { useQuery } from '@tanstack/react-query'
import { NavLink, Outlet } from 'react-router-dom'
import { getMe } from '../api/client'
import { useAuth } from '../auth/useAuth'
import HealthStatus from './HealthStatus'

export default function Layout() {
  const { logout } = useAuth()
  const { data: me } = useQuery({ queryKey: ['me'], queryFn: getMe })

  return (
    <>
      <header className="app-header">
        <h1>TRACT</h1>
        <nav>
          <NavLink to="/toys">Toys</NavLink>
          <NavLink to="/suppliers">Suppliers</NavLink>
          <NavLink to="/affected-toys">Affected toys</NavLink>
          <NavLink to="/summary">Summary</NavLink>
        </nav>
        <div className="user">
          {me && <span>{me.email}</span>}
          <button type="button" onClick={logout}>
            Log out
          </button>
        </div>
      </header>
      <main>
        <Outlet />
      </main>
      <footer>
        <HealthStatus />
      </footer>
    </>
  )
}
