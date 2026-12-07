import { useQuery } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { ApiError, getToy, type ToyPart, type ToySource } from '../api/client'
import { formatCents, formatCount } from '../format'

type SupplierSummary = ToySource['supplier'] & { parts: number }

/** Marks a supplier your Finisher flagged; the Suppliers page has the details. */
function FlaggedBadge() {
  return (
    <>
      {' '}
      <span className="flag-badge">Flagged</span>
    </>
  )
}

/** Distinct suppliers across all sources, with how many parts each supplies. */
function summarizeSuppliers(parts: ToyPart[]): SupplierSummary[] {
  const byId = new Map<string, SupplierSummary>()
  for (const part of parts) {
    const seen = new Set<string>() // Count a part once per supplier.
    for (const { supplier } of part.sources) {
      if (seen.has(supplier.supplier_id)) continue
      seen.add(supplier.supplier_id)
      const entry = byId.get(supplier.supplier_id) ?? { ...supplier, parts: 0 }
      entry.parts += 1
      byId.set(supplier.supplier_id, entry)
    }
  }
  return [...byId.values()].sort((a, b) => a.name.localeCompare(b.name))
}

function sourceLabel({ factory, supplier }: ToySource): string {
  const place = [factory.city, factory.country].filter(Boolean).join(', ')
  return `${factory.factory_id} ${factory.name} (${place}) → ${supplier.name}`
}

export default function ToyDetailPage() {
  const { id = '' } = useParams()
  const {
    data: toy,
    error,
    isPending,
  } = useQuery({
    queryKey: ['toy', id],
    queryFn: () => getToy(id),
  })

  const back = <Link to="/toys">← All toys</Link>

  if (isPending) return <p>Loading toy…</p>
  if (error instanceof ApiError && error.status === 404) {
    return (
      <section>
        {back}
        <h2>Toy not found</h2>
        <p>There is no toy with this id among your toys.</p>
      </section>
    )
  }
  if (error) {
    return (
      <section>
        {back}
        <p role="alert">Could not load the toy: {error.message}</p>
      </section>
    )
  }

  const suppliers = summarizeSuppliers(toy.parts)
  return (
    <section>
      {back}
      <h2>
        {toy.toy_code} · {toy.name}
      </h2>
      <p className="muted">
        {formatCents(toy.retail_price_cents)} retail ·{' '}
        {formatCount(toy.units_per_year)} units per year
      </p>

      <table>
        <caption>
          {toy.parts.length} {toy.parts.length === 1 ? 'part' : 'parts'}
        </caption>
        <thead>
          <tr>
            <th scope="col">Part</th>
            <th scope="col">Name</th>
            <th scope="col" className="num">
              Quantity
            </th>
            <th scope="col">Made at → for supplier</th>
          </tr>
        </thead>
        <tbody>
          {toy.parts.map((part) => (
            <tr key={part.part_id}>
              <td className="code">{part.part_id}</td>
              <td>{part.name}</td>
              <td className="num">{part.quantity}</td>
              <td>
                <ul className="sources">
                  {part.sources.map((source) => (
                    <li key={source.factory.factory_id}>
                      {sourceLabel(source)}
                      {source.supplier.flag && <FlaggedBadge />}
                    </li>
                  ))}
                </ul>
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      <h3>Suppliers this toy depends on</h3>
      <table>
        <caption>
          {suppliers.length} {suppliers.length === 1 ? 'supplier' : 'suppliers'}
        </caption>
        <thead>
          <tr>
            <th scope="col">Supplier</th>
            <th scope="col">Country</th>
            <th scope="col" className="num">
              Parts supplied
            </th>
          </tr>
        </thead>
        <tbody>
          {suppliers.map((supplier) => (
            <tr key={supplier.supplier_id}>
              <td>
                {supplier.name} ({supplier.supplier_id})
                {supplier.flag && <FlaggedBadge />}
              </td>
              <td>{supplier.hq_country}</td>
              <td className="num">{supplier.parts}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  )
}
