import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import type { AffectedToy } from '../api/client'
import { json, renderApp, stubApi } from '../test/fakeApi'

const ME = { email: 'fin-001@tract.local', finisher_id: 'FIN-001' }

const FLAG = {
  flagged_at: '2026-12-07T12:00:00Z',
  flagged_by: 'fin-001@tract.local',
  note: null,
}
const ORIENT = {
  supplier_id: 'SUP-001',
  name: 'Orient Components',
  hq_country: 'Poland',
  flag: FLAG,
}
const RAYONG = {
  name: 'Orient — Rayong Plant',
  city: 'Rayong',
  country: 'Thailand',
}

const AFFECTED: AffectedToy[] = [
  {
    id: 1,
    toy_code: 'TOY-0001',
    name: 'Comet Fort',
    paths: [
      {
        part: { part_id: 'PRT-0001', name: 'wheel', quantity: 4 },
        factory: { factory_id: 'FAC-0001', ...RAYONG },
        supplier: ORIENT,
        alternatives: [],
      },
      {
        part: { part_id: 'PRT-0002', name: 'LED array', quantity: 2 },
        factory: { factory_id: 'FAC-0002', ...RAYONG },
        supplier: ORIENT,
        alternatives: [{ supplier_id: 'SUP-002', name: 'Keyuan Works' }],
      },
    ],
  },
]

beforeEach(() => sessionStorage.setItem('tract.token', 'tok-1'))

afterEach(() => {
  vi.unstubAllGlobals()
  sessionStorage.clear()
})

test('each affected toy lists every path back to the flagged supplier', async () => {
  stubApi({
    'GET /auth/me': () => json(ME),
    'GET /affected-toys': () => json(AFFECTED),
  })
  renderApp('/affected-toys')

  const table = await screen.findByRole('table', { name: '1 affected toy' })
  const [row] = within(table).getAllByRole('row').slice(1) // Skip the header.
  expect(
    within(row)
      .getAllByRole('listitem')
      .map((li) => li.textContent),
  ).toEqual([
    'PRT-0001 wheel ×4 → FAC-0001 Orient — Rayong Plant (Rayong, Thailand) → Orient Components Flagged',
    'PRT-0002 LED array ×2 → FAC-0002 Orient — Rayong Plant (Rayong, Thailand) → Orient Components Flagged · Also made for Keyuan Works (not flagged)',
  ])
})

test('the toy name links to its detail page', async () => {
  stubApi({
    'GET /auth/me': () => json(ME),
    'GET /affected-toys': () => json(AFFECTED),
    'GET /toys/1': () =>
      json({
        ...AFFECTED[0],
        retail_price_cents: 1227,
        units_per_year: 1000,
        parts: [],
      }),
  })
  renderApp('/affected-toys')

  await userEvent
    .setup()
    .click(await screen.findByRole('link', { name: 'Comet Fort' }))

  expect(
    await screen.findByRole('heading', { name: 'TOY-0001 · Comet Fort' }),
  ).toBeInTheDocument()
})

test('with nothing affected it points to the Suppliers page', async () => {
  stubApi({
    'GET /auth/me': () => json(ME),
    'GET /affected-toys': () => json([]),
  })
  renderApp('/affected-toys')

  const message = await screen.findByText(/No toys are affected/)
  expect(
    within(message).getByRole('link', { name: 'Suppliers' }),
  ).toHaveAttribute('href', '/suppliers')
  expect(screen.queryByRole('table')).not.toBeInTheDocument()
})

test('an API error is shown', async () => {
  stubApi({
    'GET /auth/me': () => json(ME),
    'GET /affected-toys': () => json({ detail: 'Database is busy' }, 500),
  })
  renderApp('/affected-toys')

  expect(await screen.findByRole('alert')).toHaveTextContent(
    'Could not load affected toys: Database is busy',
  )
})

test('the Affected toys nav link opens the page', async () => {
  stubApi({
    'GET /auth/me': () => json(ME),
    'GET /toys': () => json([]),
    'GET /affected-toys': () => json([]),
  })
  renderApp('/toys')

  await userEvent
    .setup()
    .click(await screen.findByRole('link', { name: 'Affected toys' }))

  expect(
    await screen.findByRole('heading', { name: 'Affected toys' }),
  ).toBeInTheDocument()
})
