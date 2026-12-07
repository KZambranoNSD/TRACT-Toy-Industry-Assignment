import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import HealthStatus from './HealthStatus'

afterEach(() => vi.unstubAllGlobals())

function renderHealthStatus() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  render(
    <QueryClientProvider client={client}>
      <HealthStatus />
    </QueryClientProvider>,
  )
}

test('shows a loading message while the request is pending', () => {
  vi.stubGlobal('fetch', vi.fn().mockReturnValue(new Promise(() => {})))
  renderHealthStatus()

  expect(screen.getByText('Checking backend…')).toBeInTheDocument()
})

test('shows the status returned by the backend', async () => {
  vi.stubGlobal(
    'fetch',
    vi
      .fn()
      .mockResolvedValue({ ok: true, json: async () => ({ status: 'ok' }) }),
  )
  renderHealthStatus()

  expect(await screen.findByText('Backend status: ok')).toBeInTheDocument()
})

test('shows an error when the backend responds with a failure status', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, status: 500 }))
  renderHealthStatus()

  expect(await screen.findByRole('alert')).toHaveTextContent(
    'Backend unreachable: Health check failed with status 500',
  )
})

test('shows an error when the network request fails', async () => {
  vi.stubGlobal(
    'fetch',
    vi.fn().mockRejectedValue(new Error('Failed to fetch')),
  )
  renderHealthStatus()

  expect(await screen.findByRole('alert')).toHaveTextContent(
    'Backend unreachable: Failed to fetch',
  )
})
