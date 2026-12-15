import type { components } from '@/api/schema'
import { today } from '@/lib/dates'

export type SessionOut = components['schemas']['SessionOut']
export type SessionIn = components['schemas']['SessionIn']
export type SessionKind = SessionIn['kind']
export type LiftLog = components['schemas']['LiftLog']
export type StrengthSnapshot = components['schemas']['StrengthSnapshot']
type WeekOut = components['schemas']['WeekOut']
type BlockOut = components['schemas']['BlockOut']

const WPU = 'weighted pullup'

/** The Working set range in a set_rep such as "(3-5) x 5" or "3 x 3". */
export function setRange(setRep: string): { min: number; max: number } {
  const range = /^\((\d+)-(\d+)\)/.exec(setRep)
  if (range) return { min: Number(range[1]), max: Number(range[2]) }
  const fixed = /^(\d+) x/.exec(setRep)
  if (fixed) return { min: Number(fixed[1]), max: Number(fixed[1]) }
  return { min: 1, max: 1 }
}

/** A snapshot of one Week's plan, nothing done yet. `bodyweight` is the latest Bodyweight entry. */
export function buildSnapshot(week: WeekOut, bodyweight: number | null): StrengthSnapshot {
  return {
    lifts: week.lifts.map((lift) => {
      const top = lift.sets.find((set) => set.is_top_set) ?? lift.sets.at(-1)
      const setRep = top?.set_rep ?? ''
      const { min, max } = setRange(setRep)
      return {
        exercise: lift.exercise,
        set_rep: setRep,
        weight: top?.weight ?? 0,
        sets_min: min,
        sets_max: max,
        sets_done: 0,
        changed_weight: null,
        bar: lift.bar_label,
        bodyweight: lift.exercise === WPU ? (bodyweight ?? lift.body_weight) : null,
        skipped: false,
        notes: '',
      }
    }),
  }
}

/** A Lift is met once its minimum Working sets are done. */
export function liftMet(lift: LiftLog): boolean {
  return lift.sets_done >= lift.sets_min
}

export const KINDS: { kind: SessionKind; label: string }[] = [
  { kind: 'strength', label: 'Strength' },
  { kind: 'lss', label: 'LSS' },
  { kind: 'hic', label: 'HIC' },
  { kind: 'other', label: 'Other' },
]

export type KindCounts = Record<SessionKind, number>

export interface WeekGroup {
  monday: string
  sessions: SessionOut[]
  counts: KindCounts
}

/** The Monday on or before a local ISO date-time. */
export function mondayOf(startedAt: string): string {
  const [year = 0, month = 1, day = 1] = startedAt.slice(0, 10).split('-').map(Number)
  const date = new Date(year, month - 1, day)
  date.setDate(date.getDate() - ((date.getDay() + 6) % 7))
  return today(date)
}

/** Newest-first Sessions grouped by calendar week (Monday to Sunday). */
export function groupByWeek(sessions: SessionOut[]): WeekGroup[] {
  const groups: WeekGroup[] = []
  for (const session of sessions) {
    const monday = mondayOf(session.started_at)
    let group = groups.at(-1)
    if (group?.monday !== monday) {
      group = { monday, sessions: [], counts: { strength: 0, hic: 0, lss: 0, other: 0 } }
      groups.push(group)
    }
    group.sessions.push(session)
    group.counts[session.kind] += 1
  }
  return groups
}

/** "3 Strength · 2 LSS · 1 HIC": the kinds logged, in a fixed order. */
export function formatKindCounts(counts: KindCounts): string {
  return KINDS.filter(({ kind }) => counts[kind] > 0)
    .map(({ kind, label }) => `${String(counts[kind])} ${label}`)
    .join(' · ')
}

export interface SessionDraft {
  block: BlockOut | null
  week: number | null
  date: string
  time: string
  duration: string
  effort: string
  notes: string
  snapshot: StrengthSnapshot
}

/** A new past Session: the Block's Current Week, nothing done yet, started now. */
export function newDraft(block: BlockOut | null, bodyweight: number | null): SessionDraft {
  const weeks = block?.program.weeks ?? []
  const week = weeks.find((w) => w.number === block?.current_week) ?? weeks[0]
  const now = new Date()
  return {
    block,
    week: week?.number ?? null,
    date: today(now),
    time: `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}`,
    duration: '',
    effort: '',
    notes: '',
    snapshot: week ? buildSnapshot(week, bodyweight) : { lifts: [] },
  }
}

/** A saved Session as a draft. `block` is null when the Block was deleted. */
export function draftFrom(session: SessionOut, block: BlockOut | null): SessionDraft {
  return {
    block,
    week: session.week ?? null,
    date: session.started_at.slice(0, 10),
    time: session.started_at.slice(11, 16),
    duration: session.duration_minutes == null ? '' : String(session.duration_minutes),
    effort: session.effort == null ? '' : String(session.effort),
    notes: session.notes ?? '',
    snapshot: session.snapshot ?? { lifts: [] },
  }
}
