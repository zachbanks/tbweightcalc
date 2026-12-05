import { describe, expect, it } from 'vitest'

import { describeSet, groupChangesByWeek } from './diff'

const set = (set_rep: string, weight: number, plate_breakdown: string | null = null) => ({
  set_rep,
  weight,
  plate_breakdown,
  is_top_set: false,
})

const change = (week: number, exercise: string, set_number: number) => ({
  week,
  exercise,
  set_number,
  before: set('1 x 5', 100),
  after: set('1 x 5', 105),
})

describe('describeSet', () => {
  it('shows sets, reps and weight', () => {
    expect(describeSet(set('(3-5) x 5', 320, '(45 x 3) 2.5'))).toBe('(3-5) x 5 · 320 lb')
  })

  it('shows BW for a pull-up with no added weight', () => {
    expect(describeSet(set('3 x 5', 0, 'Bodyweight'))).toBe('3 x 5 · BW')
  })

  it('shows a dash for a set one side does not have', () => {
    expect(describeSet(null)).toBe('—')
  })
})

describe('groupChangesByWeek', () => {
  it('groups changes by week in week order', () => {
    const groups = groupChangesByWeek([change(2, 'squat', 1), change(1, 'squat', 2), change(2, 'deadlift', 3)])

    expect(groups.map((g) => g.week)).toEqual([1, 2])
    expect(groups[1]?.changes.map((c) => c.exercise)).toEqual(['squat', 'deadlift'])
  })

  it('returns no groups for no changes', () => {
    expect(groupChangesByWeek([])).toEqual([])
  })
})
