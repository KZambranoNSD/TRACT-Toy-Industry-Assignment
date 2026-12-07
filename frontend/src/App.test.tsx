import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import { json, renderApp, stubApi } from './test/fakeApi'

const ME = { email: 'fin-001@tract.local', finisher_id: 'FIN-001' }
const LOGGED_IN = {
  'GET /auth/me': () => json(ME),
  'GET /toys': () => json([]),
}

afterEach(() => {
  vi.unstubAllGlobals()
  sessionStorage.clear()
})

async function logIn(password = 'fairtoy-dev') {
  const user = userEvent.setup()
  await user.type(await screen.findByLabelText('Email'), ME.email)
  await user.type(screen.getByLabelText('Password'), password)
  await user.click(screen.getByRole('button', { name: 'Log in' }))
}

test('/toys without a token redirects to the login page', async () => {
  stubApi({})
  renderApp('/toys')

  expect(
    await screen.findByRole('heading', { name: 'Log in' }),
  ).toBeInTheDocument()
})

test('a successful login stores the token and lands on the toy list', async () => {
  const fetchMock = stubApi({
    'POST /auth/login': () =>
      json({ access_token: 'tok-1', token_type: 'bearer' }),
    ...LOGGED_IN,
  })
  renderApp('/login')
  await logIn()

  expect(
    await screen.findByRole('heading', { name: 'Toys' }),
  ).toBeInTheDocument()
  expect(await screen.findByText(ME.email)).toBeInTheDocument()
  expect(sessionStorage.getItem('tract.token')).toBe('tok-1')

  const meCall = fetchMock.mock.calls.find(([url]) =>
    String(url).endsWith('/auth/me'),
  )
  expect(new Headers(meCall?.[1]?.headers).get('Authorization')).toBe(
    'Bearer tok-1',
  )
})

test('a failed login shows the error and stays on the login page', async () => {
  stubApi({
    'POST /auth/login': () =>
      json({ detail: 'Invalid email or password' }, 401),
  })
  renderApp('/login')
  await logIn('wrong')

  expect(await screen.findByRole('alert')).toHaveTextContent(
    'Invalid email or password',
  )
  expect(screen.getByRole('heading', { name: 'Log in' })).toBeInTheDocument()
  expect(screen.queryByRole('status')).not.toBeInTheDocument()
  expect(sessionStorage.getItem('tract.token')).toBeNull()
})

test('log out clears the token and returns to the login page', async () => {
  sessionStorage.setItem('tract.token', 'tok-1')
  stubApi(LOGGED_IN)
  renderApp('/toys')

  await userEvent
    .setup()
    .click(await screen.findByRole('button', { name: 'Log out' }))

  expect(
    await screen.findByRole('heading', { name: 'Log in' }),
  ).toBeInTheDocument()
  expect(screen.queryByRole('status')).not.toBeInTheDocument()
  expect(sessionStorage.getItem('tract.token')).toBeNull()
})

test('a 401 from the API ends the session with a note', async () => {
  sessionStorage.setItem('tract.token', 'expired')
  stubApi({
    'GET /auth/me': () => json({ detail: 'Not authenticated' }, 401),
    'GET /toys': () => json([]),
  })
  renderApp('/toys')

  expect(await screen.findByRole('status')).toHaveTextContent(
    'Your session expired',
  )
  expect(screen.getByRole('heading', { name: 'Log in' })).toBeInTheDocument()
  expect(sessionStorage.getItem('tract.token')).toBeNull()
})

test('/ sends a logged-in user to the toy list', async () => {
  sessionStorage.setItem('tract.token', 'tok-1')
  stubApi(LOGGED_IN)
  renderApp('/')

  expect(
    await screen.findByRole('heading', { name: 'Toys' }),
  ).toBeInTheDocument()
  expect(await screen.findByText('Backend status: ok')).toBeInTheDocument()
})
