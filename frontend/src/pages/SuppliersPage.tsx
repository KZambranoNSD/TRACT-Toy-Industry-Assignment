import {
  keepPreviousData,
  useMutation,
  useQuery,
  useQueryClient,
  type QueryClient,
} from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import {
  flagSupplier,
  getSuppliers,
  NOTE_MAX_LENGTH,
  unflagSupplier,
  type Supplier,
} from '../api/client'
import { formatDate, matches } from '../format'

export default function SuppliersPage() {
  // Every control lives in the URL (?all=1, ?q=, ?flagged=1), so a refresh
  // or a link keeps the view.
  const [params, setParams] = useSearchParams()
  const showAll = params.get('all') === '1'
  const flaggedOnly = params.get('flagged') === '1'
  const query = params.get('q') ?? ''

  function setParam(key: string, value: string | null) {
    const next = new URLSearchParams(params)
    if (value) next.set(key, value)
    else next.delete(key)
    // Replace, not push: one history entry per view, not per keystroke.
    setParams(next, { replace: true })
  }

  const {
    data: suppliers,
    error,
    isPending,
  } = useQuery({
    queryKey: ['suppliers', { all: showAll }],
    queryFn: () => getSuppliers(showAll),
    placeholderData: keepPreviousData, // Keep the table while toggling.
  })

  const shown = suppliers?.filter(
    (s) =>
      (!flaggedOnly || s.flag !== null) &&
      matches(query, s.supplier_id, s.name, s.hq_country),
  )
  const filtering = flaggedOnly || query.trim() !== ''

  return (
    <section>
      <h2>Suppliers</h2>
      <label className="search">
        Search suppliers{' '}
        <input
          type="search"
          value={query}
          placeholder="ID, name or country"
          onChange={(e) => setParam('q', e.target.value)}
        />
      </label>
      <label className="search">
        <input
          type="checkbox"
          checked={flaggedOnly}
          onChange={(e) => setParam('flagged', e.target.checked ? '1' : null)}
        />{' '}
        Flagged only
      </label>
      <label className="search">
        <input
          type="checkbox"
          checked={showAll}
          onChange={(e) => setParam('all', e.target.checked ? '1' : null)}
        />{' '}
        Show all suppliers
      </label>
      <p className="muted">
        {showAll
          ? 'Every supplier, including those not used in your toys.'
          : 'Suppliers that make parts for your toys.'}
      </p>
      {isPending && <p>Loading suppliers…</p>}
      {error && <p role="alert">Could not load suppliers: {error.message}</p>}
      {suppliers && suppliers.length === 0 && <p>No suppliers.</p>}
      {suppliers && suppliers.length > 0 && shown?.length === 0 && (
        <p>No matches.</p>
      )}
      {suppliers && shown && shown.length > 0 && (
        <table>
          <caption>
            {filtering && `${shown.length} of `}
            {suppliers.length}{' '}
            {suppliers.length === 1 ? 'supplier' : 'suppliers'}
          </caption>
          <thead>
            <tr>
              <th scope="col">ID</th>
              <th scope="col">Name</th>
              <th scope="col">Country</th>
              {showAll && <th scope="col">In your toys</th>}
              <th scope="col">Flag</th>
            </tr>
          </thead>
          <tbody>
            {shown.map((supplier) => (
              <tr key={supplier.supplier_id}>
                <td>{supplier.supplier_id}</td>
                <td>{supplier.name}</td>
                <td>{supplier.hq_country}</td>
                {showAll && (
                  <td className={supplier.in_my_chain ? undefined : 'muted'}>
                    {supplier.in_my_chain ? 'Yes' : 'Not in your toys'}
                  </td>
                )}
                <td>
                  <FlagCell supplier={supplier} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  )
}

/**
 * The flag, or a Flag action for suppliers in your toys. Suppliers outside
 * your chain cannot be flagged (the API would answer 404).
 */
function FlagCell({ supplier }: { supplier: Supplier }) {
  const { flag } = supplier
  if (flag) {
    return (
      <div>
        <Link
          to="/affected-toys"
          className="flag-badge"
          title="See the toys this flag affects"
        >
          Flagged
        </Link>{' '}
        <span className="muted">
          {formatDate(flag.flagged_at)} by {flag.flagged_by}
        </span>
        {flag.note && <p className="flag-note">{flag.note}</p>}
        <UnflagAction supplier={supplier} />
      </div>
    )
  }
  if (!supplier.in_my_chain) return null
  return <FlagAction supplier={supplier} />
}

/** Every page that shows suppliers or flags picks up a flag change. */
function invalidateFlagViews(queryClient: QueryClient) {
  return Promise.all([
    queryClient.invalidateQueries({ queryKey: ['suppliers'] }),
    queryClient.invalidateQueries({ queryKey: ['toy'] }),
    queryClient.invalidateQueries({ queryKey: ['affected-toys'] }),
    queryClient.invalidateQueries({ queryKey: ['exposure-summary'] }),
  ])
}

/** "Unflag" asks inline first: it also clears recall statuses. */
function UnflagAction({ supplier }: { supplier: Supplier }) {
  const queryClient = useQueryClient()
  const [open, setOpen] = useState(false)
  const mutation = useMutation({
    mutationFn: () => unflagSupplier(supplier.supplier_id),
    onSuccess: () => invalidateFlagViews(queryClient),
  })

  if (!open) {
    return (
      <button
        type="button"
        aria-label={`Unflag ${supplier.name}`}
        onClick={() => setOpen(true)}
      >
        Unflag
      </button>
    )
  }

  function cancel() {
    setOpen(false)
    mutation.reset()
  }

  return (
    <div
      className="flag-form"
      role="group"
      aria-label={`Unflag ${supplier.name}`}
    >
      <p>
        Unflag {supplier.name}? Toys no longer affected lose their recall
        status.
      </p>
      <div>
        <button
          type="button"
          onClick={() => mutation.mutate()}
          disabled={mutation.isPending}
        >
          {mutation.isPending ? 'Unflagging…' : 'Confirm'}
        </button>{' '}
        <button type="button" onClick={cancel} disabled={mutation.isPending}>
          Cancel
        </button>
      </div>
      {mutation.error && (
        <p role="alert">Could not unflag: {mutation.error.message}</p>
      )}
    </div>
  )
}

/** "Flag" opens an inline note form; Confirm sends it. No browser dialogs. */
function FlagAction({ supplier }: { supplier: Supplier }) {
  const queryClient = useQueryClient()
  const [open, setOpen] = useState(false)
  const [note, setNote] = useState('')
  const mutation = useMutation({
    mutationFn: () => flagSupplier(supplier.supplier_id, note),
    onSuccess: () => invalidateFlagViews(queryClient),
  })

  if (!open) {
    return (
      <button
        type="button"
        aria-label={`Flag ${supplier.name}`}
        onClick={() => setOpen(true)}
      >
        Flag
      </button>
    )
  }

  function cancel() {
    setOpen(false)
    setNote('')
    mutation.reset()
  }

  function submit(event: FormEvent) {
    event.preventDefault()
    mutation.mutate()
  }

  return (
    <form
      className="flag-form"
      aria-label={`Flag ${supplier.name}`}
      onSubmit={submit}
    >
      <label>
        Note (optional)
        <textarea
          value={note}
          maxLength={NOTE_MAX_LENGTH}
          rows={2}
          onChange={(e) => setNote(e.target.value)}
        />
      </label>
      <div>
        <button type="submit" disabled={mutation.isPending}>
          {mutation.isPending ? 'Flagging…' : 'Confirm'}
        </button>{' '}
        <button type="button" onClick={cancel} disabled={mutation.isPending}>
          Cancel
        </button>
      </div>
      {mutation.error && (
        <p role="alert">Could not flag: {mutation.error.message}</p>
      )}
    </form>
  )
}
