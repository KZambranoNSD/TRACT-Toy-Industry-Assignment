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
    flag: null,
  },
]
const OTHER = {
  supplier_id: 'SUP-004',
  name: 'Solo Plastics',
  hq_country: 'Vietnam',
  in_my_chain: false,
  flag: null,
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
  expect(rowTexts(table)).toEqual(['SUP-001Orient ComponentsPolandFlag'])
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
    'SUP-001Orient ComponentsPolandYesFlag',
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

// Flagging (specs/2026-12-07-flag-supplier).

const FLAG = {
  flagged_at: '2026-12-07T12:00:00Z', // Midday UTC: the same date in any zone.
  flagged_by: 'fin-001@tract.local',
  note: 'Audit found minors',
}

/** A fake API whose GET reflects a flag once PUT has stored it. */
function stubFlaggable(put: (init?: RequestInit) => Response) {
  let flag: typeof FLAG | null = null
  const fetchMock = stubApi({
    'GET /auth/me': () => json(ME),
    'GET /suppliers?all=false': () => json([{ ...MINE[0], flag }]),
    'GET /suppliers?all=true': () => json([{ ...MINE[0], flag }, OTHER]),
    'PUT /suppliers/SUP-001/flag': (init) => {
      const response = put(init)
      if (response.ok) flag = FLAG
      return response
    },
  })
  const puts = () =>
    fetchMock.mock.calls.filter(([, init]) => init?.method === 'PUT')
  return { puts }
}

test('Confirm flags the supplier with the note and shows the badge', async () => {
  const { puts } = stubFlaggable(() => json(FLAG))
  renderApp('/suppliers')
  const user = userEvent.setup()

  await user.click(
    await screen.findByRole('button', { name: 'Flag Orient Components' }),
  )
  await user.type(
    screen.getByRole('textbox', { name: 'Note (optional)' }),
    'Audit found minors',
  )
  await user.click(screen.getByRole('button', { name: 'Confirm' }))

  expect(await screen.findByText('Flagged')).toBeInTheDocument()
  expect(
    screen.getByText('Dec 7, 2026 by fin-001@tract.local'),
  ).toBeInTheDocument()
  expect(screen.getByText('Audit found minors')).toBeInTheDocument()
  expect(puts()).toHaveLength(1)
  expect(JSON.parse(String(puts()[0][1]?.body))).toEqual({
    note: 'Audit found minors',
  })
  expect(
    screen.queryByRole('button', { name: 'Flag Orient Components' }),
  ).not.toBeInTheDocument()
})

test('Cancel closes the form and sends nothing', async () => {
  const { puts } = stubFlaggable(() => json(FLAG))
  renderApp('/suppliers')
  const user = userEvent.setup()

  await user.click(
    await screen.findByRole('button', { name: 'Flag Orient Components' }),
  )
  await user.type(
    screen.getByRole('textbox', { name: 'Note (optional)' }),
    'not sure',
  )
  await user.click(screen.getByRole('button', { name: 'Cancel' }))

  expect(
    screen.getByRole('button', { name: 'Flag Orient Components' }),
  ).toBeInTheDocument()
  expect(screen.queryByRole('textbox')).not.toBeInTheDocument()
  expect(screen.queryByText('Flagged')).not.toBeInTheDocument()
  expect(puts()).toHaveLength(0)
})

test('a flagged supplier shows the badge and no Flag button', async () => {
  stubApi({
    'GET /auth/me': () => json(ME),
    'GET /suppliers?all=false': () => json([{ ...MINE[0], flag: FLAG }]),
  })
  renderApp('/suppliers')

  const table = await screen.findByRole('table', { name: '1 supplier' })
  expect(within(table).getByText('Flagged')).toBeInTheDocument()
  expect(
    within(table).queryByRole('button', { name: 'Flag Orient Components' }),
  ).not.toBeInTheDocument()
})

test('suppliers outside your toys have no Flag button', async () => {
  stubFlaggable(() => json(FLAG))
  renderApp('/suppliers')
  const user = userEvent.setup()

  await user.click(
    await screen.findByRole('checkbox', { name: 'Show all suppliers' }),
  )
  await screen.findByRole('table', { name: '2 suppliers' })

  expect(
    screen.getByRole('button', { name: 'Flag Orient Components' }),
  ).toBeInTheDocument()
  expect(
    screen.queryByRole('button', { name: 'Flag Solo Plastics' }),
  ).not.toBeInTheDocument()
})

test('an API error is shown inline and the form stays open', async () => {
  stubFlaggable(() => json({ detail: 'Supplier not found' }, 404))
  renderApp('/suppliers')
  const user = userEvent.setup()

  await user.click(
    await screen.findByRole('button', { name: 'Flag Orient Components' }),
  )
  await user.click(screen.getByRole('button', { name: 'Confirm' }))

  expect(await screen.findByRole('alert')).toHaveTextContent(
    'Could not flag: Supplier not found',
  )
  expect(screen.getByRole('button', { name: 'Confirm' })).toBeEnabled()
  expect(screen.queryByText('Flagged')).not.toBeInTheDocument()
})

// Links to the affected toys (specs/2026-12-07-affected-toys).

test('the Flagged badge links to the Affected toys page', async () => {
  stubApi({
    'GET /auth/me': () => json(ME),
    'GET /suppliers?all=false': () => json([{ ...MINE[0], flag: FLAG }]),
    'GET /affected-toys': () => json([]),
  })
  renderApp('/suppliers')

  await userEvent
    .setup()
    .click(await screen.findByRole('link', { name: 'Flagged' }))

  expect(
    await screen.findByRole('heading', { name: 'Affected toys' }),
  ).toBeInTheDocument()
})

test('after flagging, the Affected toys page shows the new toy without a reload', async () => {
  let flagged = false
  const affectedToy = {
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
        supplier: { ...MINE[0], flag: FLAG },
        alternatives: [],
      },
    ],
    status: 'orders_halted',
    status_updated_at: null,
    status_updated_by: null,
  }
  const fetchMock = stubApi({
    'GET /auth/me': () => json(ME),
    'GET /suppliers?all=false': () =>
      json([{ ...MINE[0], flag: flagged ? FLAG : null }]),
    'GET /affected-toys': () => json(flagged ? [affectedToy] : []),
    'PUT /suppliers/SUP-001/flag': () => {
      flagged = true
      return json(FLAG)
    },
  })
  // Data never goes stale, so only the flag's invalidation can refetch it.
  renderApp('/affected-toys', { staleTime: Infinity })
  const user = userEvent.setup()
  const empty = await screen.findByText(/No toys are affected/)

  await user.click(within(empty).getByRole('link', { name: 'Suppliers' }))
  await user.click(
    await screen.findByRole('button', { name: 'Flag Orient Components' }),
  )
  await user.click(screen.getByRole('button', { name: 'Confirm' }))
  await user.click(await screen.findByRole('link', { name: 'Flagged' }))

  expect(
    await screen.findByRole('table', { name: '1 affected toy' }),
  ).toBeInTheDocument()
  expect(screen.getByRole('link', { name: 'Comet Fort' })).toBeInTheDocument()
  expect(
    fetchMock.mock.calls.filter(([url]) =>
      String(url).endsWith('/affected-toys'),
    ).length,
  ).toBeGreaterThanOrEqual(2)
})

// Unflag (specs/2026-12-07-unflag-recall).

/** A fake API whose flag on SUP-001 is gone once DELETE succeeds. */
function stubUnflaggable(remove: () => Response) {
  let flag: typeof FLAG | null = FLAG
  const fetchMock = stubApi({
    'GET /auth/me': () => json(ME),
    'GET /suppliers?all=false': () => json([{ ...MINE[0], flag }]),
    'GET /affected-toys': () => json(flag ? [AFFECTED_TOY] : []),
    'DELETE /suppliers/SUP-001/flag': () => {
      const response = remove()
      if (response.ok) flag = null
      return response
    },
  })
  const deletes = () =>
    fetchMock.mock.calls.filter(([, init]) => init?.method === 'DELETE')
  return { deletes }
}

const AFFECTED_TOY = {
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
      supplier: { ...MINE[0], flag: FLAG },
      alternatives: [],
    },
  ],
  status: 'recalled',
  status_updated_at: '2026-12-07T12:00:00Z',
  status_updated_by: 'fin-001@tract.local',
}

test('Confirm unflags the supplier and the Flag button returns', async () => {
  const { deletes } = stubUnflaggable(() => new Response(null, { status: 204 }))
  renderApp('/suppliers')
  const user = userEvent.setup()

  await user.click(
    await screen.findByRole('button', { name: 'Unflag Orient Components' }),
  )
  expect(
    screen.getByText(
      'Unflag Orient Components? Toys no longer affected lose their recall status.',
    ),
  ).toBeInTheDocument()
  await user.click(screen.getByRole('button', { name: 'Confirm' }))

  expect(
    await screen.findByRole('button', { name: 'Flag Orient Components' }),
  ).toBeInTheDocument()
  expect(screen.queryByText('Flagged')).not.toBeInTheDocument()
  expect(deletes()).toHaveLength(1)
})

test('Cancel keeps the flag and sends nothing', async () => {
  const { deletes } = stubUnflaggable(() => new Response(null, { status: 204 }))
  renderApp('/suppliers')
  const user = userEvent.setup()

  await user.click(
    await screen.findByRole('button', { name: 'Unflag Orient Components' }),
  )
  await user.click(screen.getByRole('button', { name: 'Cancel' }))

  expect(screen.getByText('Flagged')).toBeInTheDocument()
  expect(
    screen.getByRole('button', { name: 'Unflag Orient Components' }),
  ).toBeInTheDocument()
  expect(deletes()).toHaveLength(0)
})

test('an unflag error is shown inline and the flag stays', async () => {
  stubUnflaggable(() => json({ detail: 'Flag not found' }, 404))
  renderApp('/suppliers')
  const user = userEvent.setup()

  await user.click(
    await screen.findByRole('button', { name: 'Unflag Orient Components' }),
  )
  await user.click(screen.getByRole('button', { name: 'Confirm' }))

  expect(await screen.findByRole('alert')).toHaveTextContent(
    'Could not unflag: Flag not found',
  )
  expect(screen.getByText('Flagged')).toBeInTheDocument()
})

test('after unflagging, the Affected toys page drops the toy without a reload', async () => {
  stubUnflaggable(() => new Response(null, { status: 204 }))
  // Data never goes stale, so only the unflag's invalidation can refetch it.
  renderApp('/affected-toys', { staleTime: Infinity })
  const user = userEvent.setup()
  expect(
    await screen.findByRole('table', { name: '1 affected toy' }),
  ).toBeInTheDocument()

  await user.click(screen.getByRole('link', { name: 'Suppliers' }))
  await user.click(
    await screen.findByRole('button', { name: 'Unflag Orient Components' }),
  )
  await user.click(screen.getByRole('button', { name: 'Confirm' }))
  await screen.findByRole('button', { name: 'Flag Orient Components' })
  await user.click(screen.getByRole('link', { name: 'Affected toys' }))

  expect(await screen.findByText(/No toys are affected/)).toBeInTheDocument()
})
