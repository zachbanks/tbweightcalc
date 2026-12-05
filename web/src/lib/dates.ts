/** Local calendar date as YYYY-MM-DD (what <input type="date"> uses). */
export function today(now: Date = new Date()): string {
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${String(now.getFullYear())}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`
}

const DATE_FORMAT = new Intl.DateTimeFormat('en-US', { month: 'short', day: 'numeric', year: 'numeric' })

/** "Dec 7, 2026" for an ISO date, read as a local date (no UTC day shift). */
export function formatDate(iso: string): string {
  const [year = 0, month = 1, day = 1] = iso.split('-').map(Number)
  return DATE_FORMAT.format(new Date(year, month - 1, day))
}
