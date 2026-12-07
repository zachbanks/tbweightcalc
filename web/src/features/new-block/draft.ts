import { type LiftEntry, WEIGHTED_PULLUP, type WeekChoice } from './request'

/** Everything the New Block form holds; callers can seed it (Next block, Edit). */
export interface BlockDraft {
  presetKey: string
  exercises: string[]
  values: Record<string, LiftEntry>
  /** The name typed when ``customName`` is on; otherwise the Block gets the generated name. */
  title: string
  customName: boolean
  week: WeekChoice
}

export const EMPTY_DRAFT: BlockDraft = {
  presetKey: 'classic',
  exercises: ['squat', 'bench press', 'deadlift', WEIGHTED_PULLUP],
  values: {},
  title: '',
  customName: false,
  week: 'all',
}
