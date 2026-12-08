import { useQuery } from '@tanstack/react-query'
import { Link, useSearchParams } from 'react-router-dom'
import { getToys } from '../api/client'
import { formatCents, formatCount, matches } from '../format'

export default function ToysPage() {
  // The search lives in the URL (?q=), so a refresh or a link keeps it.
  const [params, setParams] = useSearchParams()
  const query = params.get('q') ?? ''
  const {
    data: toys,
    error,
    isPending,
  } = useQuery({
    queryKey: ['toys'],
    queryFn: getToys,
  })

  function setQuery(value: string) {
    // Replace, not push: one history entry per search, not per keystroke.
    setParams(value ? { q: value } : {}, { replace: true })
  }

  const shown = toys?.filter((toy) => matches(query, toy.toy_code, toy.name))
  const filtering = query.trim() !== ''

  return (
    <section>
      <h2>Toys</h2>
      {isPending && <p>Loading toys…</p>}
      {error && <p role="alert">Could not load toys: {error.message}</p>}
      {toys && toys.length === 0 && <p>No toys yet.</p>}
      {toys && toys.length > 0 && (
        <label className="search">
          Search toys{' '}
          <input
            type="search"
            value={query}
            placeholder="Code or name"
            onChange={(e) => setQuery(e.target.value)}
          />
        </label>
      )}
      {shown && toys && toys.length > 0 && shown.length === 0 && (
        <p>No matches.</p>
      )}
      {shown && shown.length > 0 && (
        <table>
          <caption>
            {filtering && `${shown.length} of `}
            {toys?.length} {toys?.length === 1 ? 'toy' : 'toys'}
          </caption>
          <thead>
            <tr>
              <th scope="col">Code</th>
              <th scope="col">Name</th>
              <th scope="col" className="num">
                Retail price
              </th>
              <th scope="col" className="num">
                Units per year
              </th>
            </tr>
          </thead>
          <tbody>
            {shown.map((toy) => (
              <tr key={toy.id}>
                <td>{toy.toy_code}</td>
                <td>
                  <Link to={`/toys/${toy.id}`}>{toy.name}</Link>
                </td>
                <td className="num">{formatCents(toy.retail_price_cents)}</td>
                <td className="num">{formatCount(toy.units_per_year)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  )
}
