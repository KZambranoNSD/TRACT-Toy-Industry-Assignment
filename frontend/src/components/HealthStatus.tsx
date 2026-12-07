import { useQuery } from '@tanstack/react-query'
import { getHealth } from '../api/client'

export default function HealthStatus() {
  const { data, error, isPending } = useQuery({
    queryKey: ['health'],
    queryFn: getHealth,
  })

  if (isPending) return <p>Checking backend…</p>
  if (error) return <p role="alert">Backend unreachable: {error.message}</p>
  return <p>Backend status: {data.status}</p>
}
