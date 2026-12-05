/** Weight step for the -/+ buttons, in lb. */
export const WEIGHT_STEP = 5

export interface StepOptions {
  /** Lowest weight the field takes (0 where an empty bar or no added weight is valid). */
  min?: number
  /** Where an empty field starts, usually the placeholder; 5 when it is missing or not a number. */
  fallback?: string | number
}

const PLAIN_NUMBER = /^(\d+\.?\d*|\.\d+)$/

/**
 * The field text after one step up (direction 1) or down (-1); null when the text is an
 * expression ('300 + 5%', '225x5', 'bw') that the buttons should leave alone.
 */
export function stepWeight(
  text: string,
  direction: 1 | -1,
  { min = WEIGHT_STEP, fallback }: StepOptions = {},
): string | null {
  const trimmed = text.trim()
  if (trimmed === '') {
    const start = Number(fallback)
    const value =
      typeof fallback === 'number' || (fallback !== undefined && PLAIN_NUMBER.test(fallback.trim()))
        ? start
        : WEIGHT_STEP
    return format(Math.max(min, value))
  }
  if (!PLAIN_NUMBER.test(trimmed)) return null
  return format(Math.max(min, Number(trimmed) + direction * WEIGHT_STEP))
}

/** Rounded to hundredths so 0.1 + 5 reads 5.1, without trailing zeros. */
function format(value: number): string {
  return String(Math.round(value * 100) / 100)
}
