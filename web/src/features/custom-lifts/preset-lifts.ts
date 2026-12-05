/** Most lifts in one Lift preset (the API's limit). */
export const MAX_PRESET_LIFTS = 10

/** The lifts with the one at ``index`` moved by ``delta`` places; unchanged when it would leave the list. */
export function moveLift(lifts: readonly string[], index: number, delta: number): string[] {
  const to = index + delta
  if (index < 0 || index >= lifts.length || to < 0 || to >= lifts.length) return [...lifts]
  const next = [...lifts]
  const [moved] = next.splice(index, 1)
  if (moved !== undefined) next.splice(to, 0, moved)
  return next
}

/** The lifts with ``exercise`` added at the end, unless it is there already or the preset is full. */
export function addLift(lifts: readonly string[], exercise: string): string[] {
  if (lifts.includes(exercise) || lifts.length >= MAX_PRESET_LIFTS) return [...lifts]
  return [...lifts, exercise]
}

/** The catalog lifts a preset can still add, in catalog order. */
export function liftsToAdd(catalog: readonly string[], chosen: readonly string[]): string[] {
  return chosen.length >= MAX_PRESET_LIFTS ? [] : catalog.filter((e) => !chosen.includes(e))
}
