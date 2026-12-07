import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import type { ToyDetail } from '../api/client'
import { json, renderApp, stubApi } from '../test/fakeApi'

const ME = { email: 'fin-001@tract.local', finisher_id: 'FIN-001' }

const ORIENT = {
  supplier_id: 'SUP-001',
  name: 'Orient Components',
  hq_country: 'Poland',
  flag: null,
}
const KEYUAN = {
  supplier_id: 'SUP-002',
  name: 'Keyuan Works',
  hq_country: 'India',
  flag: null,
}

const TOY: ToyDetail = {
  id: 1,
  toy_code: 'TOY-0001',
  name: 'Comet Fort',
  retail_price_cents: 1227,
  units_per_year: 1000,
  parts: [
    {
      part_id: 'PRT-0001',
      name: 'wheel',
      quantity: 4,
      sources: [
        {
          unit_cost_cents: 440,
          factory: {
            factory_id: 'FAC-0001',
            name: 'Orient — Rayong Plant',
            city: 'Rayong',
            country: 'Thailand',
          },
          supplier: ORIENT,
        },
      ],
    },
    {
      part_id: 'PRT-0002',
      name: 'LED array',
      quantity: 2,
      sources: [
        {
          unit_cost_cents: 215,
          factory: {
            factory_id: 'FAC-0002',
            name: 'Orient — Rayong Plant',
            city: 'Rayong',
            country: 'Thailand',
          },
          supplier: ORIENT,
        },
        {
          unit_cost_cents: 205,
          factory: {
            factory_id: 'FAC-0003',
            name: 'Keyuan — Noida Plant',
            city: null,
            country: 'India',
          },
          supplier: KEYUAN,
        },
      ],
    },
  ],
}

beforeEach(() => sessionStorage.setItem('tract.token', 'tok-1'))

afterEach(() => {
  vi.unstubAllGlobals()
  sessionStorage.clear()
})

function rows(table: HTMLElement): HTMLElement[] {
  return within(table).getAllByRole('row').slice(1) // Skip the header.
}

test('shows the toy header and every part with its quantity and sources', async () => {
  stubApi({ 'GET /auth/me': () => json(ME), 'GET /toys/1': () => json(TOY) })
  renderApp('/toys/1')

  expect(
    await screen.findByRole('heading', { name: 'TOY-0001 · Comet Fort' }),
  ).toBeInTheDocument()
  expect(
    screen.getByText('$12.27 retail · 1,000 units per year'),
  ).toBeInTheDocument()

  const [wheel, led] = rows(screen.getByRole('table', { name: '2 parts' }))
  expect(within(wheel).getAllByRole('cell')[2]).toHaveTextContent('4')
  expect(within(wheel).getAllByRole('listitem')).toHaveLength(1)

  // A dual-sourced part lists both sources; a missing city is left out.
  expect(within(led).getAllByRole('cell')[2]).toHaveTextContent('2')
  expect(
    within(led)
      .getAllByRole('listitem')
      .map((item) => item.textContent),
  ).toEqual([
    'FAC-0002 Orient — Rayong Plant (Rayong, Thailand) → Orient Components',
    'FAC-0003 Keyuan — Noida Plant (India) → Keyuan Works',
  ])
})

test('summarizes the distinct suppliers with how many parts each supplies', async () => {
  stubApi({ 'GET /auth/me': () => json(ME), 'GET /toys/1': () => json(TOY) })
  renderApp('/toys/1')

  const table = await screen.findByRole('table', { name: '2 suppliers' })
  expect(rows(table).map((row) => row.textContent)).toEqual([
    'Keyuan Works (SUP-002)India1',
    'Orient Components (SUP-001)Poland2',
  ])
})

test('a 404 shows Toy not found', async () => {
  stubApi({
    'GET /auth/me': () => json(ME),
    'GET /toys/74': () => json({ detail: 'Toy not found' }, 404),
  })
  renderApp('/toys/74')

  expect(
    await screen.findByRole('heading', { name: 'Toy not found' }),
  ).toBeInTheDocument()
  expect(screen.queryByRole('table')).not.toBeInTheDocument()
})

test('the back link returns to the toy list', async () => {
  stubApi({
    'GET /auth/me': () => json(ME),
    'GET /toys/1': () => json(TOY),
    'GET /toys': () => json([]),
  })
  renderApp('/toys/1')

  await userEvent
    .setup()
    .click(await screen.findByRole('link', { name: '← All toys' }))

  expect(
    await screen.findByRole('heading', { name: 'Toys' }),
  ).toBeInTheDocument()
})

test('a flagged supplier is marked in its source lines and the summary', async () => {
  const flag = {
    flagged_at: '2026-12-07T12:00:00Z',
    flagged_by: 'fin-001@tract.local',
    note: null,
  }
  const flagged: ToyDetail = {
    ...TOY,
    parts: TOY.parts.map((part) => ({
      ...part,
      sources: part.sources.map((source) =>
        source.supplier.supplier_id === 'SUP-002'
          ? { ...source, supplier: { ...KEYUAN, flag } }
          : source,
      ),
    })),
  }
  stubApi({
    'GET /auth/me': () => json(ME),
    'GET /toys/1': () => json(flagged),
  })
  renderApp('/toys/1')

  const parts = await screen.findByRole('table', { name: '2 parts' })
  expect(
    within(parts)
      .getAllByRole('listitem')
      .map((item) => item.textContent),
  ).toEqual([
    'FAC-0001 Orient — Rayong Plant (Rayong, Thailand) → Orient Components',
    'FAC-0002 Orient — Rayong Plant (Rayong, Thailand) → Orient Components',
    'FAC-0003 Keyuan — Noida Plant (India) → Keyuan Works Flagged',
  ])
  const summary = screen.getByRole('table', { name: '2 suppliers' })
  expect(rows(summary).map((row) => row.textContent)).toEqual([
    'Keyuan Works (SUP-002) FlaggedIndia1',
    'Orient Components (SUP-001)Poland2',
  ])
})
