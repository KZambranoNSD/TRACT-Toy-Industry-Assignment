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
    status: 'orders_halted',
    status_updated_at: null,
    status_updated_by: null,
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

// Recall status (specs/2026-12-07-unflag-recall).

const SAVED = {
  status: 'recall_in_progress',
  updated_at: '2026-12-07T12:00:00Z', // Midday UTC: the same date in any zone.
  updated_by: 'fin-001@tract.local',
}

/** A fake API whose GET reflects a status once PUT has stored it. */
function stubStatus(put: () => Response) {
  let toy: AffectedToy = AFFECTED[0]
  const fetchMock = stubApi({
    'GET /auth/me': () => json(ME),
    'GET /affected-toys': () => json([toy]),
    'PUT /affected-toys/1/status': () => {
      const response = put()
      if (response.ok) {
        toy = {
          ...toy,
          status: 'recall_in_progress',
          status_updated_at: SAVED.updated_at,
          status_updated_by: SAVED.updated_by,
        }
      }
      return response
    },
  })
  const puts = () =>
    fetchMock.mock.calls.filter(([, init]) => init?.method === 'PUT')
  return { puts }
}

test('an affected toy with no status set shows Orders halted', async () => {
  stubStatus(() => json(SAVED))
  renderApp('/affected-toys')

  const select = await screen.findByRole('combobox', {
    name: 'Status for Comet Fort',
  })
  expect(select).toHaveValue('orders_halted')
  expect(
    within(select)
      .getAllByRole('option')
      .map((o) => o.textContent),
  ).toEqual(['Orders halted', 'Recall in progress', 'Recalled'])
  expect(screen.queryByText(/^Updated /)).not.toBeInTheDocument()
})

test('changing the status saves it and shows who changed it and when', async () => {
  const { puts } = stubStatus(() => json(SAVED))
  renderApp('/affected-toys')

  await userEvent
    .setup()
    .selectOptions(
      await screen.findByRole('combobox', { name: 'Status for Comet Fort' }),
      'Recall in progress',
    )

  expect(
    await screen.findByText('Updated Dec 7, 2026 by fin-001@tract.local'),
  ).toBeInTheDocument()
  expect(
    screen.getByRole('combobox', { name: 'Status for Comet Fort' }),
  ).toHaveValue('recall_in_progress')
  expect(puts()).toHaveLength(1)
  expect(JSON.parse(String(puts()[0][1]?.body))).toEqual({
    status: 'recall_in_progress',
  })
})

test('a status error is shown and the saved status stays', async () => {
  stubStatus(() => json({ detail: 'Toy not found' }, 404))
  renderApp('/affected-toys')

  await userEvent
    .setup()
    .selectOptions(
      await screen.findByRole('combobox', { name: 'Status for Comet Fort' }),
      'Recalled',
    )

  expect(await screen.findByRole('alert')).toHaveTextContent(
    'Could not save the status: Toy not found',
  )
  expect(
    screen.getByRole('combobox', { name: 'Status for Comet Fort' }),
  ).toHaveValue('orders_halted')
})
