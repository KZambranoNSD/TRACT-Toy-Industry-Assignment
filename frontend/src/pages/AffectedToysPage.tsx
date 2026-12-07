import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { getAffectedToys, type AffectedPath } from '../api/client'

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
