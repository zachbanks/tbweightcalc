import type { components } from '@/api/schema'
import type { BlockDraft } from '@/features/new-block/draft'
import { matchingPreset } from '@/features/new-block/presets'
import { type LiftEntry, STANDARD_BAR, WEIGHTED_PULLUP, type WeekChoice } from '@/features/new-block/request'
import { liftName } from '@/lib/lifts'

type BlockOut = components['schemas']['BlockOut']
type Preset = components['schemas']['PresetOut']

/** Quick picks for the change to every 1RM, in percent. */
export const PERCENT_PRESETS = [2.5, 5, 10, -2.5, -5, -10] as const

/** The change to each 1RM in percent: one for all lifts, with per-lift overrides. */
export interface PercentChanges {
  all: number
  lifts: Record<string, number>
}

const PULLUP_ONLY: ReadonlySet<string> = new Set([WEIGHTED_PULLUP])
const LIFT_PREFIX = 'lift.'

/** The 1RM after a change in percent, to the nearest pound (the program reads whole-pound 1RMs). */
export function adjustOneRm(oneRm: number, percent: number): number {
  return Math.round(oneRm * (1 + percent / 100))
}

/**
 * A New Block draft that copies the Block with each 1RM changed. ``bodyweight``: lifts loaded over
 * bodyweight. Those use `bodyWeight` (the latest logged one) when given, else the Block's, and keep
 * their changed total.
 */
export function nextDraft(
  block: Pick<BlockOut, 'title' | 'weeks' | 'lifts'>,
  changes: PercentChanges,
  presets: Preset[],
  bodyweight: ReadonlySet<string> = PULLUP_ONLY,
  bodyWeight?: number,
): BlockDraft {
  const exercises = block.lifts.map((l) => l.exercise)
  const values: Record<string, LiftEntry> = {}
  for (const lift of block.lifts) {
    const total = adjustOneRm(lift.one_rm, changes.lifts[lift.exercise] ?? changes.all)
    const isPullup = bodyweight.has(lift.exercise)
    const liftBodyWeight = bodyWeight ?? lift.body_weight ?? 0
    values[lift.exercise] = {
      exercise: lift.exercise,
      oneRm: String(isPullup ? Math.max(0, total - liftBodyWeight) : total),
      reps: '',
      bodyWeight: isPullup ? String(liftBodyWeight) : '',
      barWeight: String(lift.bar_weight ?? STANDARD_BAR),
      barLabel: lift.bar_label ?? '',
      extraBars: (lift.extra_bars ?? []).map((bar) => ({
        barWeight: String(bar.bar_weight ?? STANDARD_BAR),
        barLabel: bar.bar_label ?? '',
      })),
    }
  }
  const weeks = block.weeks ?? []
  return {
    presetKey: matchingPreset(presets, exercises),
    exercises,
    values,
    title: nextTitle(block.title),
    customName: nextTitle(block.title) !== '',
    week: weeks.length === 1 ? (weeks[0] as WeekChoice) : 'all',
  }
}

/** A New Block draft that copies the Block as is (no 1RM change); the new Block gets the generated name. */
export function loadedDraft(
  block: Pick<BlockOut, 'title' | 'weeks' | 'lifts'>,
  presets: Preset[],
  bodyweight: ReadonlySet<string> = PULLUP_ONLY,
  bodyWeight?: number,
): BlockDraft {
  const draft = nextDraft(block, { all: 0, lifts: {} }, presets, bodyweight, bodyWeight)
  return { ...draft, title: '', customName: false }
}

/** "Block 1" -> "Block 2". Other titles give '' so the start date names the new Block. */
export function nextTitle(title: string): string {
  const match = /^(.*\D)(\d{1,3})$/.exec(title)
  if (!match || match[1]?.endsWith('-')) return ''
  return `${match[1] ?? ''}${String(Number(match[2]) + 1)}`
}

export function percentsToSearch(changes: PercentChanges): URLSearchParams {
  const search = new URLSearchParams({ all: String(changes.all) })
  for (const [exercise, percent] of Object.entries(changes.lifts)) search.set(LIFT_PREFIX + exercise, String(percent))
  return search
}

export function percentsFromSearch(search: URLSearchParams): PercentChanges {
  const changes: PercentChanges = { all: finite(search.get('all')) ?? 0, lifts: {} }
  for (const [key, value] of search) {
    const percent = finite(value)
    if (key.startsWith(LIFT_PREFIX) && percent !== null) changes.lifts[key.slice(LIFT_PREFIX.length)] = percent
  }
  return changes
}

/** "All lifts +5%. Bench Press -2.5%." */
export function describeChanges(changes: PercentChanges): string {
  const parts = [`All lifts ${signed(changes.all)}%.`]
  for (const [exercise, percent] of Object.entries(changes.lifts))
    parts.push(`${liftName(exercise)} ${signed(percent)}%.`)
  return parts.join(' ')
}

export function signed(value: number): string {
  return value < 0 ? `-${String(Math.abs(value))}` : `+${String(value)}`
}

function finite(text: string | null): number | null {
  if (text === null || text.trim() === '') return null
  const value = Number(text)
  return Number.isFinite(value) ? value : null
}
