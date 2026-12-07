import { createContext, useContext } from 'react'

export type Auth = {
  token: string | null
  /** True after a 401 ended the session, until the next login. */
  sessionExpired: boolean
  login: (email: string, password: string) => Promise<void>
  logout: () => void
}

export const AuthContext = createContext<Auth | null>(null)

export function useAuth(): Auth {
  const auth = useContext(AuthContext)
  if (!auth) throw new Error('useAuth must be used inside <AuthProvider>')
  return auth
}
