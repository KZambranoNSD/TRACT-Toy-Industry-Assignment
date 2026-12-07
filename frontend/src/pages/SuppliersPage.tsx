import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { getSuppliers } from '../api/client'

export default function SuppliersPage() {
  const [showAll, setShowAll] = useState(false)
  const {
    data: suppliers,
    error,
    isPending,
  } = useQuery({
    queryKey: ['suppliers', { all: showAll }],
    queryFn: () => getSuppliers(showAll),
    placeholderData: keepPreviousData, // Keep the table while toggling.
  })

  return (
    <section>
      <h2>Suppliers</h2>
      <label>
        <input
          type="checkbox"
          checked={showAll}
          onChange={(e) => setShowAll(e.target.checked)}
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
      {suppliers && suppliers.length > 0 && (
        <table>
          <caption>
            {suppliers.length}{' '}
            {suppliers.length === 1 ? 'supplier' : 'suppliers'}
          </caption>
          <thead>
            <tr>
              <th scope="col">ID</th>
              <th scope="col">Name</th>
              <th scope="col">Country</th>
              {showAll && <th scope="col">In your toys</th>}
            </tr>
          </thead>
          <tbody>
            {suppliers.map((supplier) => (
              <tr key={supplier.supplier_id}>
                <td>{supplier.supplier_id}</td>
                <td>{supplier.name}</td>
                <td>{supplier.hq_country}</td>
                {showAll && (
                  <td className={supplier.in_my_chain ? undefined : 'muted'}>
                    {supplier.in_my_chain ? 'Yes' : 'Not in your toys'}
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  )
}
