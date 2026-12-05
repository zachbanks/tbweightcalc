import type { LiftEntry } from '@/features/new-block/request'
import { daysAgo, daysBetween, formatDate } from '@/lib/dates'

import type { BodyweightEntry } from './queries'

/** The entry with the latest date; the newest one wins a tie. */
export function latestBodyweight(entries: BodyweightEntry[] | undefined): BodyweightEntry | undefined {
  let latest: BodyweightEntry | undefined
  for (const entry of entries ?? []) {
    const newer =
      latest === undefined ||
      entry.measured_on > latest.measured_on ||
      (entry.measured_on === latest.measured_on && entry.id > latest.id)
    if (newer) latest = entry
  }
  return latest
}

/** New Block row defaults: the weighted pull-up starts with the latest bodyweight. */
export function bodyweightDefaults(entries: BodyweightEntry[] | undefined): Partial<LiftEntry> {
  const latest = latestBodyweight(entries)
  return latest ? { bodyWeight: String(latest.weight) } : {}
}

/** A logged bodyweight older than this many days gets a warning. */
export const STALE_AFTER_DAYS = 30

export interface BodyweightAge {
  days: number
  /** "today", "4 days ago". */
  ago: string
  stale: boolean
}

/** How old an entry is on the given date (YYYY-MM-DD). */
export function bodyweightAge(entry: Pick<BodyweightEntry, 'measured_on'>, on: string): BodyweightAge {
  const days = daysBetween(entry.measured_on, on)
  return { days, ago: daysAgo(days), stale: days > STALE_AFTER_DAYS }
}

/** The newest entry measured on a date, if any (Settings updates it instead of adding another). */
export function entryOn(entries: BodyweightEntry[] | undefined, date: string): BodyweightEntry | undefined {
  return latestBodyweight(entries?.filter((e) => e.measured_on === date))
}

export interface BodyweightHint {
  text: string
  stale: boolean
}

/** The hint under a bodyweight field while it still holds the logged value; null once the user changes it. */
export function bodyweightHint(value: string, latest: BodyweightEntry | undefined, on: string): BodyweightHint | null {
  if (!latest || value.trim() === '' || Number(value) !== latest.weight) return null
  const age = bodyweightAge(latest, on)
  const from = `From your log, ${formatDate(latest.measured_on)}`
  return age.stale
    ? { text: `${from} (${age.ago}). Update it in Settings.`, stale: true }
    : { text: from, stale: false }
}
