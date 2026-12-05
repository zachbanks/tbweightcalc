interface BlockLifts {
  id: number
  lifts: { exercise: string; one_rm: number }[]
}

export interface LiftChange {
  exercise: string
  from: number | null
  to: number | null
  changeLb: number | null
  changePercent: number | null
}

/** 1RM change per lift between two Blocks. Lifts in only one Block have no change. */
export function compareBlocks(from: BlockLifts, to: BlockLifts): LiftChange[] {
  const before = new Map(from.lifts.map((l) => [l.exercise, l.one_rm]))
  const after = new Map(to.lifts.map((l) => [l.exercise, l.one_rm]))
  const exercises = [...after.keys(), ...[...before.keys()].filter((e) => !after.has(e))]
  return exercises.map((exercise) => {
    const a = before.get(exercise) ?? null
    const b = after.get(exercise) ?? null
    const both = a !== null && b !== null
    return {
      exercise,
      from: a,
      to: b,
      changeLb: both ? Math.round((b - a) * 10) / 10 : null,
      changePercent: both ? Math.round(((b - a) / a) * 1000) / 10 : null,
    }
  })
}

/** The Blocks to compare: the chosen ones, else the newest (or chosen 'to') and the Block before it. */
export function defaultPair(
  blocks: { id: number }[],
  from: number | null,
  to: number | null,
): { from: number | null; to: number | null } {
  const target = to ?? blocks[0]?.id ?? null
  if (from !== null) return { from, to: target }
  const index = blocks.findIndex((b) => b.id === target)
  return { from: index >= 0 ? (blocks[index + 1]?.id ?? null) : null, to: target }
}
