import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { vi } from 'vitest'
import App from '../App'

type Handler = (init?: RequestInit) => Response

export function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

/**
 * Stub fetch with handlers keyed by "METHOD /path?query" or "METHOD /path".
 * /health always answers ok; anything else unmatched is a 404.
 */
export function stubApi(routes: Record<string, Handler>) {
  const all: Record<string, Handler> = {
    'GET /health': () => json({ status: 'ok' }),
    ...routes,
  }
  const fetchMock = vi.fn(
    async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = new URL(String(input))
      const method = init?.method ?? 'GET'
      const handler =
        all[`${method} ${url.pathname}${url.search}`] ??
        all[`${method} ${url.pathname}`]
      return handler
        ? handler(init)
        : json({ detail: `No fake for ${method} ${url}` }, 404)
    },
  )
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

/** Render the whole app at a path, with a fresh query cache and no retries. */
export function renderApp(path: string) {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[path]}>
        <App />
      </MemoryRouter>
    </QueryClientProvider>,
  )
}
