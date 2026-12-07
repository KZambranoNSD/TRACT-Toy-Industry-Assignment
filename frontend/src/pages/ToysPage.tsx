import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { getToys } from '../api/client'
import { formatCents, formatCount } from '../format'

export default function ToysPage() {
  const {
    data: toys,
    error,
    isPending,
  } = useQuery({
    queryKey: ['toys'],
    queryFn: getToys,
  })

  return (
    <section>
      <h2>Toys</h2>
      {isPending && <p>Loading toys…</p>}
      {error && <p role="alert">Could not load toys: {error.message}</p>}
      {toys && toys.length === 0 && <p>No toys yet.</p>}
      {toys && toys.length > 0 && (
        <table>
          <caption>
            {toys.length} {toys.length === 1 ? 'toy' : 'toys'}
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
            {toys.map((toy) => (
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
