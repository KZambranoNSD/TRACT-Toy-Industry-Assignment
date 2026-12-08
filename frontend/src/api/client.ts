import { getToken } from '../auth/tokenStorage'

const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

export type Health = { status: string }

export type Me = { email: string; finisher_id: string }

export type Toy = {
  id: number
  toy_code: string
  name: string
  retail_price_cents: number
  units_per_year: number
}

/** A Finisher's flag on a supplier: who, when (ISO 8601, UTC) and why. */
export type FlagInfo = {
  flagged_at: string
  flagged_by: string
  note: string | null
}

/** The API's limit on a flag note. */
export const NOTE_MAX_LENGTH = 500

export type ToySource = {
  unit_cost_cents: number
  factory: {
    factory_id: string
    name: string
    city: string | null // Missing in the source data for some factories.
    country: string
  }
  supplier: {
    supplier_id: string
    name: string
    hq_country: string
    flag: FlagInfo | null // Only ever your own Finisher's flag.
  }
}

export type ToyPart = {
  part_id: string
  name: string
  quantity: number
  sources: ToySource[] // Two for a dual-sourced part.
}

export type ToyDetail = Toy & { parts: ToyPart[] }

/** One way a toy reaches a supplier you flagged: part → factory → supplier. */
export type AffectedPath = {
  part: { part_id: string; name: string; quantity: number } // Per toy.
  factory: ToySource['factory']
  supplier: {
    supplier_id: string
    name: string
    hq_country: string
    flag: FlagInfo // Your own flag.
  }
  // The part's other suppliers you have not flagged (dual-sourced parts).
  alternatives: { supplier_id: string; name: string }[]
}

/** Where an affected toy is, in order. Any status may follow any other. */
export type RecallStatus = 'orders_halted' | 'recall_in_progress' | 'recalled'

export const RECALL_STATUS_LABELS: Record<RecallStatus, string> = {
  orders_halted: 'Orders halted',
  recall_in_progress: 'Recall in progress',
  recalled: 'Recalled',
}

export type AffectedToy = {
  id: number
  toy_code: string
  name: string
  paths: AffectedPath[] // By part ID, then factory ID.
  status: RecallStatus // orders_halted until you set another.
  status_updated_at: string | null // ISO 8601, UTC; null until set.
  status_updated_by: string | null
}

export type ToyStatus = {
  status: RecallStatus
  updated_at: string
  updated_by: string
}

export type Supplier = {
  supplier_id: string
  name: string
  hq_country: string
  in_my_chain: boolean
  flag: FlagInfo | null // Only ever your own Finisher's flag.
}

export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

let onUnauthorized: (() => void) | null = null

/** Called when a request made with a token gets a 401 (expired or bad token). */
export function setUnauthorizedHandler(handler: (() => void) | null): void {
  onUnauthorized = handler
}

async function errorMessage(response: Response): Promise<string> {
  try {
    const body = await response.json()
    if (typeof body.detail === 'string') return body.detail
  } catch {
    // No JSON body: fall through to the generic message.
  }
  return `Request failed with status ${response.status}`
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = getToken()
  const headers = new Headers(init.headers)
  if (token) headers.set('Authorization', `Bearer ${token}`)

  const response = await fetch(`${API_URL}${path}`, { ...init, headers })
  // Only a request that carried a token means the session ended; a 401 from
  // the login form itself is just a wrong password.
  if (response.status === 401 && token) onUnauthorized?.()
  if (!response.ok) {
    throw new ApiError(response.status, await errorMessage(response))
  }
  // 204 No Content (e.g. unflag) has no body to parse.
  if (response.status === 204) return undefined as T
  return response.json()
}

export async function getHealth(): Promise<Health> {
  const response = await fetch(`${API_URL}/health`)
  if (!response.ok) {
    throw new Error(`Health check failed with status ${response.status}`)
  }
  return response.json()
}

export function login(
  email: string,
  password: string,
): Promise<{ access_token: string; token_type: string }> {
  return request('/auth/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  })
}

export function getMe(): Promise<Me> {
  return request('/auth/me')
}

export function getToys(): Promise<Toy[]> {
  return request('/toys')
}

export function getToy(id: string): Promise<ToyDetail> {
  return request(`/toys/${encodeURIComponent(id)}`)
}

export function getSuppliers(all: boolean): Promise<Supplier[]> {
  return request(`/suppliers?all=${all}`)
}

/** Your toys that reach a supplier you flagged, with every path. */
export function getAffectedToys(): Promise<AffectedToy[]> {
  return request('/affected-toys')
}

/** Flag a supplier in your chain. Flagging again returns the first flag. */
export function flagSupplier(
  supplierId: string,
  note: string,
): Promise<FlagInfo> {
  return request(`/suppliers/${encodeURIComponent(supplierId)}/flag`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ note: note.trim() || null }),
  })
}

/**
 * Unflag a supplier you flagged. Toys no longer affected by any of your flags
 * lose their recall status.
 */
export function unflagSupplier(supplierId: string): Promise<void> {
  return request(`/suppliers/${encodeURIComponent(supplierId)}/flag`, {
    method: 'DELETE',
  })
}

/** Set the recall status of one of your affected toys. */
export function setToyStatus(
  toyId: number,
  status: RecallStatus,
): Promise<ToyStatus> {
  return request(`/affected-toys/${toyId}/status`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ status }),
  })
}

/** Your exposure in numbers, counted from the same trace as getAffectedToys. */
export type ExposureSummary = {
  affected_toys: number
  total_toys: number
  affected_parts: number // Distinct parts on the affected toys' paths.
  total_parts: number
  flagged_suppliers: number
  total_suppliers: number // Suppliers used in your toys.
  by_status: Record<RecallStatus, number> // All three present.
}

export function getExposureSummary(): Promise<ExposureSummary> {
  return request('/exposure-summary')
}
