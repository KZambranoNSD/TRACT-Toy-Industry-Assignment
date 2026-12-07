import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { json, renderApp, stubApi } from '../test/fakeApi'

const ME = { email: 'fin-001@tract.local', finisher_id: 'FIN-001' }
const MINE = [
  {
    supplier_id: 'SUP-001',
    name: 'Orient Components',
    hq_country: 'Poland',
    in_my_chain: true,
  },
]
const OTHER = {
  supplier_id: 'SUP-004',
  name: 'Solo Plastics',
  hq_country: 'Vietnam',
  in_my_chain: false,
}

beforeEach(() => sessionStorage.setItem('tract.token', 'tok-1'))

afterEach(() => {
  vi.unstubAllGlobals()
  sessionStorage.clear()
})

function stubSuppliers() {
  return stubApi({
    'GET /auth/me': () => json(ME),
    'GET /suppliers?all=false': () => json(MINE),
    'GET /suppliers?all=true': () => json([...MINE, OTHER]),
  })
}

function rowTexts(table: HTMLElement): string[] {
  return within(table)
    .getAllByRole('row')
    .slice(1) // Skip the header.
    .map((row) => row.textContent ?? '')
}

test('lists only suppliers in your toys by default', async () => {
  const fetchMock = stubSuppliers()
  renderApp('/suppliers')

  const table = await screen.findByRole('table', { name: '1 supplier' })
  expect(rowTexts(table)).toEqual(['SUP-001Orient ComponentsPoland'])
  expect(
    screen.getByRole('checkbox', { name: 'Show all suppliers' }),
  ).not.toBeChecked()
  expect(
    fetchMock.mock.calls.some(([url]) => String(url).endsWith('all=true')),
  ).toBe(false)
})

test('show all asks the API for every supplier and marks those outside your toys', async () => {
  const fetchMock = stubSuppliers()
  renderApp('/suppliers')
  await screen.findByRole('table', { name: '1 supplier' })

  await userEvent
    .setup()
    .click(screen.getByRole('checkbox', { name: 'Show all suppliers' }))

  const table = await screen.findByRole('table', { name: '2 suppliers' })
  expect(rowTexts(table)).toEqual([
    'SUP-001Orient ComponentsPolandYes',
    'SUP-004Solo PlasticsVietnamNot in your toys',
  ])
  expect(
    fetchMock.mock.calls.some(([url]) =>
      String(url).endsWith('/suppliers?all=true'),
    ),
  ).toBe(true)
})

test('unchecking show all goes back to your own suppliers', async () => {
  stubSuppliers()
  renderApp('/suppliers')
  const user = userEvent.setup()
  const toggle = await screen.findByRole('checkbox', {
    name: 'Show all suppliers',
  })

  await user.click(toggle)
  await screen.findByRole('table', { name: '2 suppliers' })
  await user.click(toggle)

  expect(
    await screen.findByRole('table', { name: '1 supplier' }),
  ).toBeInTheDocument()
  expect(screen.queryByText('Not in your toys')).not.toBeInTheDocument()
})

test('the Suppliers nav link opens the page', async () => {
  stubApi({
    'GET /auth/me': () => json(ME),
    'GET /toys': () => json([]),
    'GET /suppliers?all=false': () => json(MINE),
  })
  renderApp('/toys')

  await userEvent
    .setup()
    .click(await screen.findByRole('link', { name: 'Suppliers' }))

  expect(
    await screen.findByRole('heading', { name: 'Suppliers' }),
  ).toBeInTheDocument()
})
