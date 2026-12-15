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

/** A Block's dates for display: "Not started", "Started …", "… – …" or "Ended …". */
export function formatBlockDates(start: string | null, end: string | null, on: string = today()): string {
  if (start && end) return `${formatDate(start)} – ${formatDate(end)}`
  // ISO dates compare correctly as strings.
  if (start) return `${start > on ? 'Starts' : 'Started'} ${formatDate(start)}`
  if (end) return `Ended ${formatDate(end)}`
  return 'Not started'
}

/** Finish Block applies to a Block with no end date whose start date is not after `on`. */
export function canFinishBlock(start: string | null, end: string | null, on: string = today()): boolean {
  return !end && !(start && start > on)
}

const DAY_MS = 24 * 60 * 60 * 1000

/** Whole calendar days from one ISO date to another (negative when `to` is earlier). DST-safe. */
export function daysBetween(from: string, to: string): number {
  return Math.round((utcDay(to) - utcDay(from)) / DAY_MS)
}

/** "today", "yesterday", "4 days ago" (or "tomorrow", "in 3 days" for a future date). */
export function daysAgo(days: number): string {
  if (days === 0) return 'today'
  if (days === 1) return 'yesterday'
  if (days === -1) return 'tomorrow'
  return days > 0 ? `${String(days)} days ago` : `in ${String(-days)} days`
}

function utcDay(iso: string): number {
  const [year = 0, month = 1, day = 1] = iso.split('-').map(Number)
  return Date.UTC(year, month - 1, day)
}
