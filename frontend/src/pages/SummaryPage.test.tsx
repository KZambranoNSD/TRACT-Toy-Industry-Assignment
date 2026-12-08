import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import type { AffectedToy, ExposureSummary, RecallStatus } from '../api/client'
import { json, renderApp, stubApi } from '../test/fakeApi'

const ME = { email: 'fin-001@tract.local', finisher_id: 'FIN-001' }

const SUMMARY: ExposureSummary = {
  affected_toys: 13,
  total_toys: 36,
  affected_parts: 7,
  total_parts: 381,
  flagged_suppliers: 1,
  total_suppliers: 49,
  by_status: { orders_halted: 11, recall_in_progress: 1, recalled: 1 },
}

const NOTHING: ExposureSummary = {
  ...SUMMARY,
  affected_toys: 0,
  affected_parts: 0,
  flagged_suppliers: 0,
  by_status: { orders_halted: 0, recall_in_progress: 0, recalled: 0 },
}

beforeEach(() => sessionStorage.setItem('tract.token', 'tok-1'))

afterEach(() => {
  vi.unstubAllGlobals()
  sessionStorage.clear()
})

function stubSummary(summary: ExposureSummary) {
  stubApi({
    'GET /auth/me': () => json(ME),
    'GET /exposure-summary': () => json(summary),
    'GET /affected-toys': () => json([]),
  })
}

test('shows each number out of its total and the toys per status', async () => {
  stubSummary(SUMMARY)
  renderApp('/summary')

  expect(
    await screen.findByRole('link', { name: '13 of 36 toys affected' }),
  ).toBeInTheDocument()
  expect(
    screen.getByRole('link', { name: '7 of 381 parts affected' }),
  ).toBeInTheDocument()
  expect(
    screen.getByRole('link', { name: '1 of 49 suppliers flagged' }),
  ).toBeInTheDocument()
  const table = screen.getByRole('table', { name: 'Affected toys by status' })
  expect(
    within(table)
      .getAllByRole('row')
      .slice(1) // Skip the header.
      .map((row) => row.textContent),
  ).toEqual(['Orders halted11', 'Recall in progress1', 'Recalled1'])
  expect(screen.queryByText(/Nothing is flagged/)).not.toBeInTheDocument()
})

test('each tile opens the Affected toys page', async () => {
  stubSummary(SUMMARY)
  renderApp('/summary')

  await userEvent
    .setup()
    .click(await screen.findByRole('link', { name: '7 of 381 parts affected' }))

  expect(
    await screen.findByRole('heading', { name: 'Affected toys' }),
  ).toBeInTheDocument()
})

test('with nothing flagged it shows zeros and points to Suppliers', async () => {
  stubSummary(NOTHING)
  renderApp('/summary')

  const message = await screen.findByText(/Nothing is flagged/)
  expect(
    within(message).getByRole('link', { name: 'Suppliers' }),
  ).toHaveAttribute('href', '/suppliers')
  expect(
    screen.getByRole('link', { name: '0 of 36 toys affected' }),
  ).toBeInTheDocument()
})

test('an API error is shown', async () => {
  stubApi({
    'GET /auth/me': () => json(ME),
    'GET /exposure-summary': () => json({ detail: 'Database is busy' }, 500),
  })
  renderApp('/summary')

  expect(await screen.findByRole('alert')).toHaveTextContent(
    'Could not load the summary: Database is busy',
  )
})

test('the Summary nav link opens the page', async () => {
  stubApi({
    'GET /auth/me': () => json(ME),
    'GET /toys': () => json([]),
    'GET /exposure-summary': () => json(SUMMARY),
  })
  renderApp('/toys')

  await userEvent
    .setup()
    .click(await screen.findByRole('link', { name: 'Summary' }))

  expect(
    await screen.findByRole('heading', { name: 'Summary' }),
  ).toBeInTheDocument()
})

// Stays current after flag, unflag and status changes.

const FLAG = {
  flagged_at: '2026-12-08T12:00:00Z',
  flagged_by: 'fin-001@tract.local',
  note: null,
}
const ORIENT = {
  supplier_id: 'SUP-001',
  name: 'Orient Components',
  hq_country: 'Poland',
  in_my_chain: true,
}

/** A fake API whose summary follows the flag and status it has stored. */
function stubLive(flagged: boolean) {
  let flag = flagged ? FLAG : null
  let status: RecallStatus = 'orders_halted'
  const toy = (): AffectedToy => ({
    id: 1,
    toy_code: 'TOY-0001',
    name: 'Comet Fort',
    paths: [
      {
        part: { part_id: 'PRT-0001', name: 'wheel', quantity: 4 },
        factory: {
          factory_id: 'FAC-0001',
          name: 'Orient — Rayong Plant',
          city: 'Rayong',
          country: 'Thailand',
        },
        supplier: { ...ORIENT, flag: FLAG },
        alternatives: [],
      },
    ],
    status,
    status_updated_at: null,
    status_updated_by: null,
  })
  stubApi({
    'GET /auth/me': () => json(ME),
    'GET /suppliers?all=false': () => json([{ ...ORIENT, flag }]),
    'GET /affected-toys': () => json(flag ? [toy()] : []),
    'GET /exposure-summary': () =>
      json({
        affected_toys: flag ? 1 : 0,
        total_toys: 1,
        affected_parts: flag ? 1 : 0,
        total_parts: 2,
        flagged_suppliers: flag ? 1 : 0,
        total_suppliers: 2,
        by_status: {
          orders_halted: flag && status === 'orders_halted' ? 1 : 0,
          recall_in_progress: 0,
          recalled: flag && status === 'recalled' ? 1 : 0,
        },
      }),
    'PUT /suppliers/SUP-001/flag': () => {
      flag = FLAG
      return json(FLAG)
    },
    'DELETE /suppliers/SUP-001/flag': () => {
      flag = null
      return new Response(null, { status: 204 })
    },
    'PUT /affected-toys/1/status': (init) => {
      status = JSON.parse(String(init?.body)).status
      return json({ status, updated_at: FLAG.flagged_at, updated_by: ME.email })
    },
  })
}

/** Data never goes stale, so only an invalidation can refetch the summary. */
function renderSummary() {
  renderApp('/summary', { staleTime: Infinity })
  return userEvent.setup()
}

test('the summary updates after flagging, without a reload', async () => {
  stubLive(false)
  const user = renderSummary()
  await screen.findByRole('link', { name: '0 of 1 toy affected' })

  await user.click(nav('Suppliers'))
  await user.click(
    await screen.findByRole('button', { name: 'Flag Orient Components' }),
  )
  await user.click(screen.getByRole('button', { name: 'Confirm' }))
  await screen.findByRole('button', { name: 'Unflag Orient Components' })
  await user.click(nav('Summary'))

  expect(
    await screen.findByRole('link', { name: '1 of 1 toy affected' }),
  ).toBeInTheDocument()
})

test('the summary updates after unflagging, without a reload', async () => {
  stubLive(true)
  const user = renderSummary()
  await screen.findByRole('link', { name: '1 of 1 toy affected' })

  await user.click(nav('Suppliers'))
  await user.click(
    await screen.findByRole('button', { name: 'Unflag Orient Components' }),
  )
  await user.click(screen.getByRole('button', { name: 'Confirm' }))
  await screen.findByRole('button', { name: 'Flag Orient Components' })
  await user.click(nav('Summary'))

  expect(
    await screen.findByRole('link', { name: '0 of 1 toy affected' }),
  ).toBeInTheDocument()
})

test('the summary updates after a status change, without a reload', async () => {
  stubLive(true)
  const user = renderSummary()
  await screen.findByRole('link', { name: '1 of 1 toy affected' })

  await user.click(nav('Affected toys'))
  await user.selectOptions(
    await screen.findByRole('combobox', { name: 'Status for Comet Fort' }),
    'Recalled',
  )
  await screen.findByRole('combobox', { name: 'Status for Comet Fort' })
  await user.click(nav('Summary'))

  const table = await screen.findByRole('table', {
    name: 'Affected toys by status',
  })
  // The cached summary shows first; wait for the refetched counts.
  await waitFor(() =>
    expect(
      within(table)
        .getAllByRole('row')
        .slice(1)
        .map((row) => row.textContent),
    ).toEqual(['Orders halted0', 'Recall in progress0', 'Recalled1']),
  )
})

/** A link in the header nav; pages can have links with the same name. */
function nav(name: string) {
  return within(screen.getByRole('navigation')).getByRole('link', { name })
}
