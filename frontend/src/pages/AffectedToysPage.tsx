import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import {
  getAffectedToys,
  RECALL_STATUS_LABELS,
  setToyStatus,
  type AffectedPath,
  type AffectedToy,
  type RecallStatus,
} from '../api/client'
import { formatDate } from '../format'

function pathLabel({ part, factory, supplier }: AffectedPath): string {
  const place = [factory.city, factory.country].filter(Boolean).join(', ')
  return (
    `${part.part_id} ${part.name} ×${part.quantity} → ` +
    `${factory.factory_id} ${factory.name} (${place}) → ${supplier.name}`
  )
}

/**
 * Your toys that use a part made for a supplier you flagged, each with every
 * path back to that supplier. A part with any flagged source counts: the data
 * does not say which source supplied which units.
 */
export default function AffectedToysPage() {
  const {
    data: toys,
    error,
    isPending,
  } = useQuery({
    queryKey: ['affected-toys'],
    queryFn: getAffectedToys,
  })

  return (
    <section>
      <h2>Affected toys</h2>
      <p className="muted">
        Toys that use a part made for a supplier you flagged, traced back
        through the part and factory.
      </p>
      {isPending && <p>Loading affected toys…</p>}
      {error && (
        <p role="alert">Could not load affected toys: {error.message}</p>
      )}
      {toys && toys.length === 0 && (
        <p>
          No toys are affected. Flag a supplier on the{' '}
          <Link to="/suppliers">Suppliers</Link> page to trace its toys.
        </p>
      )}
      {toys && toys.length > 0 && (
        <table>
          <caption>
            {toys.length} affected {toys.length === 1 ? 'toy' : 'toys'}
          </caption>
          <thead>
            <tr>
              <th scope="col">Code</th>
              <th scope="col">Toy</th>
              <th scope="col">Status</th>
              <th scope="col">Part → made at → for flagged supplier</th>
            </tr>
          </thead>
          <tbody>
            {toys.map((toy) => (
              <tr key={toy.id}>
                <td className="code">{toy.toy_code}</td>
                <td>
                  <Link to={`/toys/${toy.id}`}>{toy.name}</Link>
                </td>
                <td>
                  <StatusCell toy={toy} />
                </td>
                <td>
                  <ul className="sources">
                    {toy.paths.map((path) => (
                      <li
                        key={`${path.part.part_id} ${path.factory.factory_id}`}
                      >
                        {pathLabel(path)}{' '}
                        <span className="flag-badge">Flagged</span>
                        {path.alternatives.length > 0 && (
                          <span className="muted">
                            {' '}
                            · Also made for{' '}
                            {path.alternatives
                              .map((s) => s.name)
                              .join(', ')}{' '}
                            (not flagged)
                          </span>
                        )}
                      </li>
                    ))}
                  </ul>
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
 * The toy's recall status as a dropdown; a change saves at once. Any status
 * may follow any other, so a mis-click can be undone.
 */
function StatusCell({ toy }: { toy: AffectedToy }) {
  const queryClient = useQueryClient()
  const mutation = useMutation({
    mutationFn: (status: RecallStatus) => setToyStatus(toy.id, status),
    // Stays pending until the list is refetched, so the value never flickers.
    onSuccess: () =>
      Promise.all([
        queryClient.invalidateQueries({ queryKey: ['affected-toys'] }),
        queryClient.invalidateQueries({ queryKey: ['exposure-summary'] }),
      ]),
  })

  return (
    <div>
      <select
        aria-label={`Status for ${toy.name}`}
        value={mutation.isPending ? mutation.variables : toy.status}
        disabled={mutation.isPending}
        onChange={(e) => mutation.mutate(e.target.value as RecallStatus)}
      >
        {Object.entries(RECALL_STATUS_LABELS).map(([value, label]) => (
          <option key={value} value={value}>
            {label}
          </option>
        ))}
      </select>
      {toy.status_updated_at && (
        <p className="muted flag-note">
          Updated {formatDate(toy.status_updated_at)} by {toy.status_updated_by}
        </p>
      )}
      {mutation.error && (
        <p role="alert">Could not save the status: {mutation.error.message}</p>
      )}
    </div>
  )
}
