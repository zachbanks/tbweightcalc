import type { components } from '@/api/schema'
import { formatWeight } from '@/lib/lifts'

export type SetChange = components['schemas']['SetChange']
type SetLine = components['schemas']['SetOut']

/** "(3-5) x 5 · 320 lb"; "—" for a set one side does not have. */
export function describeSet(set: SetLine | null | undefined): string {
  if (!set) return '—'
  const bodyweightOnly = set.plate_breakdown === 'Bodyweight' && set.weight <= 0
  return `${set.set_rep} · ${bodyweightOnly ? 'BW' : formatWeight(set.weight)}`
}

export interface WeekChanges {
  week: number
  changes: SetChange[]
}

/** Changes per week, in week order; the order inside a week stays as given. */
export function groupChangesByWeek(changes: SetChange[]): WeekChanges[] {
  const groups = new Map<number, SetChange[]>()
  for (const change of changes) {
    groups.set(change.week, [...(groups.get(change.week) ?? []), change])
  }
  return [...groups.entries()].sort(([a], [b]) => a - b).map(([week, list]) => ({ week, changes: list }))
}
