const usd = new Intl.NumberFormat('en-US', {
  style: 'currency',
  currency: 'USD',
})

/** The API sends money as integer cents: 1227 -> "$12.27". */
export function formatCents(cents: number): string {
  return usd.format(cents / 100)
}

/** An ISO 8601 timestamp as a date in the browser's time zone: "Dec 7, 2026". */
export function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString('en-US', { dateStyle: 'medium' })
}

export function formatCount(n: number): string {
  return n.toLocaleString('en-US')
}
