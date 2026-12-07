import { useQueryClient } from '@tanstack/react-query'
import {
  useCallback,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react'
import { useNavigate } from 'react-router-dom'
import { login as apiLogin, setUnauthorizedHandler } from '../api/client'
import { clearToken, getToken, setToken } from './tokenStorage'
import { AuthContext, type Auth } from './useAuth'

export default function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient()
  const navigate = useNavigate()
  const [token, setTokenState] = useState(getToken)
  const [sessionExpired, setSessionExpired] = useState(false)

  // Clearing the query cache matters for isolation: the next user in this
  // tab must never see the previous Finisher's cached data.
  const endSession = useCallback(
    (expired: boolean) => {
      clearToken()
      queryClient.clear()
      setTokenState(null)
      setSessionExpired(expired)
      navigate('/login', { replace: true })
    },
    [queryClient, navigate],
  )

  useEffect(() => {
    setUnauthorizedHandler(() => endSession(true))
    return () => setUnauthorizedHandler(null)
  }, [endSession])

  const login = useCallback(
    async (email: string, password: string) => {
      const { access_token } = await apiLogin(email, password)
      setToken(access_token)
      queryClient.clear()
      setTokenState(access_token)
      setSessionExpired(false)
    },
    [queryClient],
  )

  const logout = useCallback(() => endSession(false), [endSession])

  const auth = useMemo<Auth>(
    () => ({ token, sessionExpired, login, logout }),
    [token, sessionExpired, login, logout],
  )
  return <AuthContext.Provider value={auth}>{children}</AuthContext.Provider>
}
