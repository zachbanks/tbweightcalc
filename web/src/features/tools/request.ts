import type { components } from '@/api/schema'

import { positiveNumber, STANDARD_BAR, type ValidationIssue } from '../new-block/request'

export type PlatesRequest = components['schemas']['PlatesIn']
export type OneRmRequest = components['schemas']['OneRmIn']

/** Plate calculator request; null until there is a weight. A blank or unreadable bar is the standard 45 lb. */
export function buildPlatesRequest(weight: string, bar: string): PlatesRequest | null {
  const total = positiveNumber(weight)
  if (total === null) return null
  const barWeight = bar.trim() === '0' ? 0 : (positiveNumber(bar) ?? STANDARD_BAR)
  return { weight: total, bar_weight: barWeight }
}

/** 1RM estimator request; blank reps is a single. The server checks the rep range. */
export function buildOneRmRequest(weight: string, reps: string): OneRmRequest | null {
  const lifted = positiveNumber(weight)
  const count = reps.trim() === '' ? 1 : Number(reps)
  if (lifted === null || !Number.isFinite(count)) return null
  return { weight: lifted, reps: count }
}

/** The first API validation message, readable. */
export function toolErrorMessage(error: unknown): string {
  const detail = (error as { detail?: ValidationIssue[] } | undefined)?.detail
  const msg = Array.isArray(detail) ? detail[0]?.msg : undefined
  return msg ? msg.replace(/^Value error, /, '') : 'Could not calculate'
}
