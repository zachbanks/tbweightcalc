import { describe, expect, it } from 'vitest'

import {
  adjustOneRm,
  describeChanges,
  loadedDraft,
  nextDraft,
  nextTitle,
  type PercentChanges,
  percentsFromSearch,
  percentsToSearch,
} from './next-block'

const PRESETS = [
  { key: 'classic', name: 'Classic', exercises: ['squat', 'bench press', 'deadlift'] },
  { key: 'front-squat', name: 'Front-Squat Block', exercises: ['front squat', 'bench press', 'deadlift'] },
]

const block = {
  title: 'Block 1',
  weeks: null,
  lifts: [
    { exercise: 'squat', one_rm: 400, one_rm_input: '400', bar_weight: 45, bar_label: null },
    { exercise: 'bench press', one_rm: 300, bar_weight: 45 },
    { exercise: 'deadlift', one_rm: 500, bar_weight: 25, bar_label: 'Axle Bar' },
    { exercise: 'weighted pullup', one_rm: 245, body_weight: 200, bar_weight: 45 },
  ],
}

describe('adjustOneRm', () => {
  it('adds a percentage and rounds to the pound', () => {
    expect(adjustOneRm(400, 5)).toBe(420)
    expect(adjustOneRm(300, -2.5)).toBe(293)
    expect(adjustOneRm(315, 2.5)).toBe(323)
  })
})

describe('loadedDraft', () => {
  it('copies the Block as is and keeps the generated name', () => {
    const draft = loadedDraft({ ...block, title: 'Spring 9', weeks: [3] }, PRESETS)
    expect(draft.exercises).toEqual(['squat', 'bench press', 'deadlift', 'weighted pullup'])
    expect(draft.values.squat?.oneRm).toBe('400')
    expect(draft.values.deadlift).toMatchObject({ oneRm: '500', barWeight: '25', barLabel: 'Axle Bar' })
    expect(draft.week).toBe(3)
    expect(draft).toMatchObject({ title: '', customName: false })
  })
})

describe('nextDraft', () => {
  it('applies the change for all lifts, with per-lift overrides', () => {
    const draft = nextDraft(block, { all: 5, lifts: { 'bench press': -2.5 } }, PRESETS)
    expect(draft.exercises).toEqual(['squat', 'bench press', 'deadlift', 'weighted pullup'])
    expect(draft.presetKey).toBe('classic')
    expect(draft.week).toBe('all')
    expect(draft.title).toBe('Block 2')
    expect(draft.values.squat?.oneRm).toBe('420')
    expect(draft.values['bench press']?.oneRm).toBe('293')
  })

  it('keeps the bar of each lift', () => {
    const draft = nextDraft(block, { all: 0, lifts: {} }, PRESETS)
    expect(draft.values.deadlift).toMatchObject({ oneRm: '500', barWeight: '25', barLabel: 'Axle Bar' })
  })

  it('keeps the bar options of each lift', () => {
    const withOptions = {
      ...block,
      lifts: [
        { exercise: 'squat', one_rm: 400, bar_weight: 45, extra_bars: [{ bar_weight: 25, bar_label: 'Axle Bar' }] },
      ],
    }
    const draft = nextDraft(withOptions, { all: 0, lifts: {} }, PRESETS)
    expect(draft.values.squat?.extraBars).toEqual([{ barWeight: '25', barLabel: 'Axle Bar' }])
  })

  it('changes the weighted pull-up total and keeps the bodyweight', () => {
    const draft = nextDraft(block, { all: 10, lifts: {} }, PRESETS)
    // 245 + 10% = 269.5, so 270 total: 70 added at 200 lb.
    expect(draft.values['weighted pullup']).toMatchObject({ oneRm: '70', bodyWeight: '200' })
  })

  it('uses the latest logged bodyweight and keeps the pull-up total', () => {
    const draft = nextDraft(block, { all: 10, lifts: {} }, PRESETS, undefined, 190)
    // 270 total at 190 lb bodyweight: 80 added.
    expect(draft.values['weighted pullup']).toMatchObject({ oneRm: '80', bodyWeight: '190' })
  })

  it('never asks for less than bodyweight on the pull-up', () => {
    const light = { ...block, lifts: [{ exercise: 'weighted pullup', one_rm: 205, body_weight: 200, bar_weight: 45 }] }
    expect(nextDraft(light, { all: -10, lifts: {} }, PRESETS).values['weighted pullup']?.oneRm).toBe('0')
  })

  it('keeps a single week and picks Custom when no preset matches', () => {
    const odd = { ...block, weeks: [3], lifts: [{ exercise: 'rdl', one_rm: 300, bar_weight: 45 }] }
    const draft = nextDraft(odd, { all: 5, lifts: {} }, PRESETS)
    expect(draft.week).toBe(3)
    expect(draft.presetKey).toBe('custom')
  })
})

describe('nextTitle', () => {
  it('counts up a number at the end', () => {
    expect(nextTitle('Block 1')).toBe('Block 2')
    expect(nextTitle('Spring 9')).toBe('Spring 10')
  })

  it('leaves other titles blank so the start date names the Block', () => {
    expect(nextTitle('Block 2026-12-07')).toBe('')
    expect(nextTitle('Heavy')).toBe('')
  })
})

describe('percents in the URL', () => {
  const changes: PercentChanges = { all: 5, lifts: { 'bench press': -2.5 } }

  it('round-trips', () => {
    const search = percentsToSearch(changes)
    expect(search.toString()).toBe('all=5&lift.bench+press=-2.5')
    expect(percentsFromSearch(search)).toEqual(changes)
  })

  it('ignores values that are not numbers', () => {
    expect(percentsFromSearch(new URLSearchParams('all=x&lift.squat=abc'))).toEqual({ all: 0, lifts: {} })
  })
})

describe('describeChanges', () => {
  it('says what changes', () => {
    expect(describeChanges({ all: 5, lifts: { 'bench press': -2.5 } })).toBe('All lifts +5%. Bench Press -2.5%.')
    expect(describeChanges({ all: 0, lifts: {} })).toBe('All lifts +0%.')
  })
})

describe('nextDraft with custom lifts', () => {
  it('splits a custom bodyweight lift into added weight and bodyweight and picks a custom preset', () => {
    const custom = {
      title: 'Dips',
      weeks: null,
      lifts: [
        { exercise: 'Pin Press', one_rm: 200, bar_weight: 45 },
        { exercise: 'Weighted Dip', one_rm: 250, body_weight: 200, bar_weight: 45 },
      ],
    }
    const presets = [...PRESETS, { key: 'custom-1', name: 'Dip Day', exercises: ['Pin Press', 'Weighted Dip'] }]

    const draft = nextDraft(custom, { all: 0, lifts: {} }, presets, new Set(['weighted pullup', 'Weighted Dip']))

    expect(draft.presetKey).toBe('custom-1')
    expect(draft.values['Weighted Dip']).toMatchObject({ oneRm: '50', bodyWeight: '200' })
    expect(draft.values['Pin Press']).toMatchObject({ oneRm: '200', bodyWeight: '' })
  })
})
