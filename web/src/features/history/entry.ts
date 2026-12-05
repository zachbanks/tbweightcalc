import type { components } from '@/api/schema'
import { positiveNumber, WEIGHTED_PULLUP } from '@/features/new-block/request'

export type OneRmEntry = components['schemas']['OneRmEntryOut']
export type OneRmEntryIn = components['schemas']['OneRmEntryIn']
export type ManualKind = OneRmEntryIn['kind']
export type ChangeUnit = NonNullable<OneRmEntryIn['change_unit']>

/** The add/edit entry form, as typed (raw strings). */
export interface EntryForm {
  exercise: string
  kind: ManualKind
  date: string
  /** Tested: the 1RM. Estimated: the set weight. Adjusted: the base. Pull-up: added weight. */
  weight: string
  reps: string
  change: string
  changeUnit: ChangeUnit
  bodyWeight: string
  note: string
}

export function emptyForm(exercise: string, date: string, bodyWeight = ''): EntryForm {
  return { exercise, kind: 'tested', date, weight: '', reps: '', change: '', changeUnit: 'lb', bodyWeight, note: '' }
}

/** The request for a complete form; null while something is missing. ``isPullup``: loaded over bodyweight. */
export function buildEntryRequest(form: EntryForm, isPullup = form.exercise === WEIGHTED_PULLUP): OneRmEntryIn | null {
  const weight = isPullup ? nonNegative(form.weight) : positiveNumber(form.weight)
  if (weight === null) return null

  // A blank date is null so the server defaults it to today.
  const date = form.date.trim()
  const request: OneRmEntryIn = { exercise: form.exercise, kind: form.kind, entry_date: date || null, weight }
  if (form.kind === 'estimated') {
    const reps = Number(form.reps)
    if (!form.reps.trim() || !Number.isInteger(reps) || reps < 1) return null
    request.reps = reps
  }
  if (form.kind === 'adjusted') {
    const change = Number(form.change)
    if (!form.change.trim() || !Number.isFinite(change)) return null
    request.change = change
    request.change_unit = form.changeUnit
  }
  if (isPullup) {
    const bodyWeight = positiveNumber(form.bodyWeight)
    if (bodyWeight === null) return null
    request.body_weight = bodyWeight
  }
  request.note = form.note.trim()
  return request
}

/** The form to edit an entry. An entry from a Block becomes a tested 1RM. */
export function formFromEntry(entry: OneRmEntry): EntryForm {
  const kind = entry.kind === 'block' ? 'tested' : entry.kind
  return {
    exercise: entry.exercise,
    kind,
    date: entry.entry_date,
    weight: String(kind === 'tested' ? entry.weight : (entry.base ?? entry.weight)),
    reps: entry.reps === null ? '' : String(entry.reps),
    change: entry.change === null ? '' : String(entry.change),
    changeUnit: entry.change_unit ?? 'lb',
    bodyWeight: entry.body_weight === null ? '' : String(entry.body_weight),
    note: entry.note,
  }
}

export interface ChartPoint {
  id: number
  date: string
  oneRm: number
}

/** One lift's entries, oldest first, for the chart. */
export function chartPoints(entries: OneRmEntry[], exercise: string): ChartPoint[] {
  return entries
    .filter((e) => e.exercise === exercise)
    .sort((a, b) => a.entry_date.localeCompare(b.entry_date) || a.id - b.id)
    .map((e) => ({ id: e.id, date: e.entry_date, oneRm: e.one_rm }))
}

/** How the 1RM was found, for example "Estimated from 300 x 5". */
export function describeEntry(entry: OneRmEntry): string {
  switch (entry.kind) {
    case 'tested':
      return 'Tested'
    case 'block':
      return 'From a Block'
    case 'estimated':
      return `Estimated from ${String(entry.base ?? entry.weight)} x ${String(entry.reps ?? 1)}`
    case 'adjusted': {
      const change = entry.change ?? 0
      const sign = change < 0 ? '-' : '+'
      const amount = entry.change_unit === 'percent' ? `${String(Math.abs(change))}%` : `${String(Math.abs(change))} lb`
      return `Adjusted ${String(entry.base ?? entry.weight)} ${sign} ${amount}`
    }
  }
}

function nonNegative(text: string): number | null {
  const value = Number(text.trim())
  return text.trim() !== '' && Number.isFinite(value) && value >= 0 ? value : null
}
