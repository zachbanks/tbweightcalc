import type { LiftEntry } from '@/features/new-block/request'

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
