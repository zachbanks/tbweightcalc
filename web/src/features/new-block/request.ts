import type { components } from '@/api/schema'

export type CalculateRequest = components['schemas']['CalculateIn']
type LiftRequest = components['schemas']['LiftIn']

export const WEIGHTED_PULLUP = 'weighted pullup'

/** One lift row as typed in the form (raw strings). */
export interface LiftEntry {
  exercise: string
  oneRm: string
  bodyWeight: string
}

/** Turn form rows into a calculate request; null when nothing can be calculated yet. */
export function buildCalculateRequest(entries: LiftEntry[], title: string): CalculateRequest | null {
  const lifts = entries.flatMap((entry) => {
    const lift = toLiftRequest(entry)
    return lift ? [lift] : []
  })
  if (lifts.length === 0) return null

  const trimmed = title.trim()
  return trimmed ? { lifts, title: trimmed } : { lifts }
}

function toLiftRequest(entry: LiftEntry): LiftRequest | null {
  const oneRm = positiveNumber(entry.oneRm)
  if (oneRm === null) return null
  if (entry.exercise !== WEIGHTED_PULLUP) return { exercise: entry.exercise, one_rm: oneRm }

  const bodyWeight = positiveNumber(entry.bodyWeight)
  return bodyWeight === null ? null : { exercise: entry.exercise, one_rm: oneRm, body_weight: bodyWeight }
}

function positiveNumber(text: string): number | null {
  const value = Number(text.trim())
  return text.trim() !== '' && Number.isFinite(value) && value > 0 ? value : null
}
