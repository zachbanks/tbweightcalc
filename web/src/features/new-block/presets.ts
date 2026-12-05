/** The New Block screen's own choice of lifts, next to the presets. */
export const CUSTOM = 'custom'

const WEIGHTED_PULLUP = 'weighted pullup'

/**
 * The key of the preset with exactly these lifts, or with them less the weighted pull-up (which can be added to any
 * preset); Custom when none has them.
 */
export function matchingPreset(presets: readonly { key: string; exercises: string[] }[], exercises: string[]): string {
  const all = exercises.join('|')
  const lifts = exercises.filter((e) => e !== WEIGHTED_PULLUP).join('|')
  const preset =
    presets.find((p) => p.exercises.join('|') === all) ?? presets.find((p) => p.exercises.join('|') === lifts)
  return preset?.key ?? CUSTOM
}
