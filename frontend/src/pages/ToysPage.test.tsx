import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { json, renderApp, stubApi } from '../test/fakeApi'

const ME = { email: 'fin-001@tract.local', finisher_id: 'FIN-001' }

beforeEach(() => sessionStorage.setItem('tract.token', 'tok-1'))

afterEach(() => {
  vi.unstubAllGlobals()
  sessionStorage.clear()
})

test('renders the toys from the API with formatted prices', async () => {
  stubApi({
    'GET /auth/me': () => json(ME),
    'GET /toys': () =>
      json([
        {
          id: 1,
          toy_code: 'TOY-0001',
          name: 'Comet Fort',
          retail_price_cents: 1227,
          units_per_year: 1000,
        },
        {
          id: 7,
          toy_code: 'TOY-0002',
          name: 'Pixel Camp',
          retail_price_cents: 3950,
          units_per_year: 500,
        },
      ]),
  })
  renderApp('/toys')

  const table = await screen.findByRole('table', { name: '2 toys' })
  const rows = within(table).getAllByRole('row').slice(1) // Skip the header.
  expect(rows.map((row) => row.textContent)).toEqual([
    'TOY-0001Comet Fort$12.271,000',
    'TOY-0002Pixel Camp$39.50500',
  ])
})

test('shows the empty state when the Finisher has no toys', async () => {
  stubApi({
    'GET /auth/me': () => json(ME),
    'GET /toys': () => json([]),
  })
  renderApp('/toys')

  expect(await screen.findByText('No toys yet.')).toBeInTheDocument()
  expect(screen.queryByRole('table')).not.toBeInTheDocument()
})

test('shows an error when the toys cannot be loaded', async () => {
  stubApi({
    'GET /auth/me': () => json(ME),
    'GET /toys': () => json({ detail: 'Server error' }, 500),
  })
  renderApp('/toys')

  expect(await screen.findByRole('alert')).toHaveTextContent(
    'Could not load toys: Server error',
  )
})

test('clicking a toy name opens its detail page', async () => {
  stubApi({
    'GET /auth/me': () => json(ME),
    'GET /toys': () =>
      json([
        {
          id: 7,
          toy_code: 'TOY-0002',
          name: 'Pixel Camp',
          retail_price_cents: 3950,
          units_per_year: 500,
        },
      ]),
    'GET /toys/7': () =>
      json({
        id: 7,
        toy_code: 'TOY-0002',
        name: 'Pixel Camp',
        retail_price_cents: 3950,
        units_per_year: 500,
        parts: [],
      }),
  })
  renderApp('/toys')

  await userEvent
    .setup()
    .click(await screen.findByRole('link', { name: 'Pixel Camp' }))

  expect(
    await screen.findByRole('heading', { name: 'TOY-0002 · Pixel Camp' }),
  ).toBeInTheDocument()
})

// Search (specs/2026-12-08-search-filter-polish).

const TOYS = [
  {
    id: 1,
    toy_code: 'TOY-0001',
    name: 'Comet Fort',
    retail_price_cents: 1227,
    units_per_year: 1000,
  },
  {
    id: 7,
    toy_code: 'TOY-0002',
    name: 'Pixel Camp',
    retail_price_cents: 3950,
    units_per_year: 500,
  },
]

function names(table: HTMLElement): string[] {
  return within(table)
    .getAllByRole('row')
    .slice(1) // Skip the header.
    .map((row) => within(row).getAllByRole('cell')[1].textContent ?? '')
}

test('search matches a name ignoring case and surrounding spaces', async () => {
  stubApi({ 'GET /auth/me': () => json(ME), 'GET /toys': () => json(TOYS) })
  renderApp('/toys')
  const user = userEvent.setup()

  await user.type(
    await screen.findByRole('searchbox', { name: 'Search toys' }),
    '  COMET ',
  )

  const table = screen.getByRole('table', { name: '1 of 2 toys' })
  expect(names(table)).toEqual(['Comet Fort'])
})

test('search matches a toy code', async () => {
  stubApi({ 'GET /auth/me': () => json(ME), 'GET /toys': () => json(TOYS) })
  renderApp('/toys')

  await userEvent
    .setup()
    .type(
      await screen.findByRole('searchbox', { name: 'Search toys' }),
      'toy-0002',
    )

  expect(names(screen.getByRole('table', { name: '1 of 2 toys' }))).toEqual([
    'Pixel Camp',
  ])
})

test('no match shows No matches instead of a table', async () => {
  stubApi({ 'GET /auth/me': () => json(ME), 'GET /toys': () => json(TOYS) })
  renderApp('/toys')

  await userEvent
    .setup()
    .type(await screen.findByRole('searchbox', { name: 'Search toys' }), 'zzz')

  expect(screen.getByText('No matches.')).toBeInTheDocument()
  expect(screen.queryByRole('table')).not.toBeInTheDocument()
})

test('clearing the search shows every toy again', async () => {
  stubApi({ 'GET /auth/me': () => json(ME), 'GET /toys': () => json(TOYS) })
  renderApp('/toys')
  const user = userEvent.setup()
  const box = await screen.findByRole('searchbox', { name: 'Search toys' })

  await user.type(box, 'comet')
  await user.clear(box)

  expect(screen.getByRole('table', { name: '2 toys' })).toBeInTheDocument()
})

test('a search in the URL is applied on load', async () => {
  stubApi({ 'GET /auth/me': () => json(ME), 'GET /toys': () => json(TOYS) })
  renderApp('/toys?q=pixel')

  const table = await screen.findByRole('table', { name: '1 of 2 toys' })
  expect(names(table)).toEqual(['Pixel Camp'])
  expect(screen.getByRole('searchbox', { name: 'Search toys' })).toHaveValue(
    'pixel',
  )
})
