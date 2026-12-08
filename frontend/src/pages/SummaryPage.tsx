import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import {
  getExposureSummary,
  RECALL_STATUS_LABELS,
  type RecallStatus,
} from '../api/client'
import { formatCount } from '../format'

function plural(n: number, one: string, many: string): string {
  return n === 1 ? one : many
}

/**
 * Your child labor exposure at a glance. Every number is counted from the
 * same trace as the Affected toys page, which each tile opens.
 */
export default function SummaryPage() {
  const {
    data: summary,
    error,
    isPending,
  } = useQuery({
    queryKey: ['exposure-summary'],
    queryFn: getExposureSummary,
  })

  return (
    <section>
      <h2>Summary</h2>
      {isPending && <p>Loading summary…</p>}
      {error && <p role="alert">Could not load the summary: {error.message}</p>}
      {summary && (
        <>
          {summary.flagged_suppliers === 0 && (
            <p>
              Nothing is flagged, so no toys are affected. Flag a supplier on
              the <Link to="/suppliers">Suppliers</Link> page to see your
              exposure.
            </p>
          )}
          <ul className="tiles">
            <Tile
              value={summary.affected_toys}
              total={summary.total_toys}
              label={`${plural(summary.total_toys, 'toy', 'toys')} affected`}
            />
            <Tile
              value={summary.affected_parts}
              total={summary.total_parts}
              label={`${plural(summary.total_parts, 'part', 'parts')} affected`}
            />
            <Tile
              value={summary.flagged_suppliers}
              total={summary.total_suppliers}
              label={`${plural(summary.total_suppliers, 'supplier', 'suppliers')} flagged`}
            />
          </ul>
          <table>
            <caption>Affected toys by status</caption>
            <thead>
              <tr>
                <th scope="col">Status</th>
                <th scope="col" className="num">
                  Toys
                </th>
              </tr>
            </thead>
            <tbody>
              {(
                Object.entries(RECALL_STATUS_LABELS) as [RecallStatus, string][]
              ).map(([status, label]) => (
                <tr key={status}>
                  <td>{label}</td>
                  <td className="num">
                    {formatCount(summary.by_status[status])}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
    </section>
  )
}

/** One number out of its total, linking to the trace it was counted from. */
function Tile({
  value,
  total,
  label,
}: {
  value: number
  total: number
  label: string
}) {
  return (
    <li>
      <Link to="/affected-toys" className="tile">
        <span className="tile-value">{formatCount(value)}</span> of{' '}
        {formatCount(total)} {label}
      </Link>
    </li>
  )
}
