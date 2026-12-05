/**
 * Display names for template lift ids ("rdl" -> "RDL", "bench press" -> "Bench Press"). Your own lifts keep the
 * name as you typed it, unless it is all lower case.
 */
const SPECIAL: Record<string, string> = {
  rdl: 'RDL',
  'weighted pullup': 'Weighted Pull-up',
}

export function liftName(exercise: string): string {
  if (SPECIAL[exercise]) return SPECIAL[exercise]
  return exercise === exercise.toLowerCase() ? exercise.replace(/\b\w/g, (c) => c.toUpperCase()) : exercise
}

export function formatWeight(lb: number): string {
  return `${Number.isInteger(lb) ? lb : lb.toFixed(1)} lb`
}
