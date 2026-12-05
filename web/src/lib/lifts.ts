/** Display names for template lift ids ("rdl" -> "RDL", "bench press" -> "Bench Press"). */
const SPECIAL: Record<string, string> = {
  rdl: 'RDL',
  'weighted pullup': 'Weighted Pull-up',
}

export function liftName(exercise: string): string {
  return SPECIAL[exercise] ?? exercise.replace(/\b\w/g, (c) => c.toUpperCase())
}

export function formatWeight(lb: number): string {
  return `${Number.isInteger(lb) ? lb : lb.toFixed(1)} lb`
}
