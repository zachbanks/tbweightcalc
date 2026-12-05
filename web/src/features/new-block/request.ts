import type { components } from '@/api/schema'

export type CalculateRequest = components['schemas']['CalculateIn']
type LiftRequest = components['schemas']['LiftIn']

export const WEIGHTED_PULLUP = 'weighted pullup'
export const STANDARD_BAR = 45
/** The catalog kind of lifts loaded over bodyweight: the weighted pull-up and custom bodyweight lifts. */
export const BODYWEIGHT_KIND = 'wpu'

const PULLUP_ONLY: ReadonlySet<string> = new Set([WEIGHTED_PULLUP])

/** Lifts that take bodyweight (added weight over bodyweight), from the lift catalog. */
export function bodyweightLifts(lifts: readonly { exercise: string; kind: string }[] | undefined): ReadonlySet<string> {
  if (!lifts) return PULLUP_ONLY
  return new Set([WEIGHTED_PULLUP, ...lifts.filter((l) => l.kind === BODYWEIGHT_KIND).map((l) => l.exercise)])
}

export type WeekChoice = 'all' | 1 | 2 | 3 | 4 | 5 | 6

/** One lift row as typed in the form (raw strings; the server reads the 1RM text). */
export interface LiftEntry {
  exercise: string
  /** 1RM, weight for reps, or an expression ("300 + 5%"). Pull-up: added weight or "bw". */
  oneRm: string
  reps: string
  bodyWeight: string
  barWeight: string
  /** Named bar shown in the lift heading; '' for none. */
  barLabel: string
}

export interface BlockOptions {
  title: string
  week: WeekChoice
  /** Lifts that take bodyweight; the weighted pull-up when not given. */
  bodyweight?: ReadonlySet<string>
}

/** Turn form rows into a calculate request; null when nothing can be calculated yet. */
export function buildCalculateRequest(entries: LiftEntry[], options: BlockOptions): CalculateRequest | null {
  const bodyweight = options.bodyweight ?? PULLUP_ONLY
  const lifts = entries.flatMap((entry) => {
    const lift = toLiftRequest(entry, bodyweight.has(entry.exercise))
    return lift ? [lift] : []
  })
  if (lifts.length === 0) return null

  const request: CalculateRequest = { lifts }
  const title = options.title.trim()
  if (title) request.title = title
  if (options.week !== 'all') request.weeks = [options.week]
  return request
}

function toLiftRequest(entry: LiftEntry, isBodyweight: boolean): LiftRequest | null {
  const text = entry.oneRm.trim()
  if (!text) return null

  const reps = Number(entry.reps)
  const oneRmInput = Number.isInteger(reps) && reps > 1 ? `${text}x${String(reps)}` : text
  const lift: LiftRequest = {
    exercise: entry.exercise,
    one_rm_input: oneRmInput,
    // A typed 0 (no bar, e.g. a loaded belt) is kept; blank or unreadable is the standard bar.
    bar_weight: nonNegativeNumber(entry.barWeight) ?? STANDARD_BAR,
  }
  if (entry.barLabel) lift.bar_label = entry.barLabel
  if (!isBodyweight) return lift

  const bodyWeight = positiveNumber(entry.bodyWeight)
  return bodyWeight === null ? null : { ...lift, body_weight: bodyWeight }
}

export function positiveNumber(text: string): number | null {
  const value = Number(text.trim())
  return text.trim() !== '' && Number.isFinite(value) && value > 0 ? value : null
}

export function nonNegativeNumber(text: string): number | null {
  const value = Number(text.trim())
  return text.trim() !== '' && Number.isFinite(value) && value >= 0 ? value : null
}

export interface ValidationIssue {
  loc: (string | number)[]
  msg: string
}

const GENERIC_CALCULATE_ERROR = 'Could not calculate the program'

/**
 * Read an API error body. FastAPI sends validation issues as an array ``detail``; other errors (401, 403, ...)
 * send a string ``detail``, shown as a general message. Issues without an array ``loc`` are skipped.
 */
export function calculateErrorDetail(error: unknown): { issues: ValidationIssue[]; message: string } {
  const detail: unknown = typeof error === 'object' && error !== null ? (error as { detail?: unknown }).detail : null
  if (typeof detail === 'string' && detail.trim()) return { issues: [], message: detail }
  const issues = (Array.isArray(detail) ? detail : []).filter(isValidationIssue)
  return { issues, message: issues[0]?.msg ?? GENERIC_CALCULATE_ERROR }
}

function isValidationIssue(issue: unknown): issue is ValidationIssue {
  if (typeof issue !== 'object' || issue === null) return false
  const { loc, msg } = issue as { loc?: unknown; msg?: unknown }
  return Array.isArray(loc) && typeof msg === 'string'
}

/** API validation errors keyed by the exercise they belong to. */
export function liftErrors(request: CalculateRequest | null, detail: ValidationIssue[]): Record<string, string> {
  const errors: Record<string, string> = {}
  for (const issue of detail) {
    if (!Array.isArray(issue.loc)) continue
    const [, field, index] = issue.loc
    if (field !== 'lifts' || typeof index !== 'number') continue
    const exercise = request?.lifts[index]?.exercise
    if (exercise) errors[exercise] = issue.msg.replace(/^Value error, /, '')
  }
  return errors
}
