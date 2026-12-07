const usd = new Intl.NumberFormat('en-US', {
  style: 'currency',
  currency: 'USD',
})

/** The API sends money as integer cents: 1227 -> "$12.27". */
export function formatCents(cents: number): string {
  return usd.format(cents / 100)
}

export function formatCount(n: number): string {
  return n.toLocaleString('en-US')
}
