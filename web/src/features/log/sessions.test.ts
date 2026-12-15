import { describe, expect, it } from 'vitest'

import type { components } from '@/api/schema'

import { buildSnapshot, formatKindCounts, groupByWeek, liftMet, setRange } from './sessions'

type WeekOut = components['schemas']['WeekOut']
type SessionOut = components['schemas']['SessionOut']

describe('setRange', () => {
  it('reads a range of Working sets', () => {
    expect(setRange('(3-5) x 5')).toEqual({ min: 3, max: 5 })
  })

  it('reads a fixed number of sets', () => {
    expect(setRange('3 x 3')).toEqual({ min: 3, max: 3 })
  })

  it('falls back to one set for text it cannot read', () => {
    expect(setRange('AMRAP')).toEqual({ min: 1, max: 1 })
  })
})

const week: WeekOut = {
  number: 2,
  percent: 80,
  lifts: [
    {
      exercise: 'squat',
      one_rm: 400,
      body_weight: null,
      bar_weight: 45,
      bar_label: null,
      sets: [
        { set_rep: '2 x 5', weight: 45, plate_breakdown: null, is_top_set: false },
        { set_rep: '(3-5) x 5', weight: 320, plate_breakdown: '(45 x 3) 2.5', is_top_set: true },
      ],
      alternates: [],
    },
    {
      exercise: 'weighted pullup',
      one_rm: 45,
      body_weight: 200,
      bar_weight: 0,
      bar_label: null,
      sets: [{ set_rep: '(3-5) x 3', weight: 15, plate_breakdown: null, is_top_set: true }],
      alternates: [],
    },
  ],
}

describe('buildSnapshot', () => {
  it('keeps each Lift’s Working set with no sets done yet', () => {
    const snapshot = buildSnapshot(week, 205)

    expect(snapshot.lifts[0]).toEqual({
      exercise: 'squat',
      set_rep: '(3-5) x 5',
      weight: 320,
      sets_min: 3,
      sets_max: 5,
      sets_done: 0,
      changed_weight: null,
      bar: null,
      bodyweight: null,
      skipped: false,
      notes: '',
    })
  })

  it('fills the weighted pull-up bodyweight from the latest entry', () => {
    expect(buildSnapshot(week, 205).lifts[1]?.bodyweight).toBe(205)
    expect(buildSnapshot(week, null).lifts[1]?.bodyweight).toBe(200)
  })
})

describe('liftMet', () => {
  it('is met once the minimum sets are done', () => {
    const [lift] = buildSnapshot(week, null).lifts
    if (!lift) throw new Error('no lift')
    expect(liftMet({ ...lift, sets_done: 2 })).toBe(false)
    expect(liftMet({ ...lift, sets_done: 3 })).toBe(true)
  })
})

function session(id: string, kind: SessionOut['kind'], started_at: string): SessionOut {
  return {
    id,
    kind,
    started_at,
    ended_at: null,
    duration_minutes: null,
    effort: null,
    notes: '',
    block_id: null,
    week: null,
    snapshot: null,
    updated_at: '2026-12-14T00:00:00Z',
    changed_at: '2026-12-14T00:00:00Z',
    deleted_at: null,
  }
}

describe('groupByWeek', () => {
  it('groups newest-first Sessions by the Monday of their week, with counts by kind', () => {
    const groups = groupByWeek([
      session('sun', 'other', '2026-12-13T23:30:00'),
      session('mon', 'strength', '2026-12-07T06:00:00'),
      session('prev', 'lss', '2026-12-06T08:00:00'),
    ])

    expect(groups.map((g) => [g.monday, g.sessions.map((s) => s.id)])).toEqual([
      ['2026-12-07', ['sun', 'mon']],
      ['2026-11-30', ['prev']],
    ])
    expect(groups[0]?.counts).toEqual({ strength: 1, hic: 0, lss: 0, other: 1 })
  })
})

describe('formatKindCounts', () => {
  it('lists the kinds logged, in a fixed order', () => {
    expect(formatKindCounts({ strength: 3, hic: 1, lss: 2, other: 0 })).toBe('3 Strength · 2 LSS · 1 HIC')
  })
})
