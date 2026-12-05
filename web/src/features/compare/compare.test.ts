import { describe, expect, it } from 'vitest'

import { compareBlocks, defaultPair } from './compare'

const from = {
  id: 1,
  lifts: [
    { exercise: 'squat', one_rm: 400 },
    { exercise: 'bench press', one_rm: 300 },
    { exercise: 'rdl', one_rm: 315 },
  ],
}
const to = {
  id: 2,
  lifts: [
    { exercise: 'squat', one_rm: 420 },
    { exercise: 'bench press', one_rm: 292.5 },
    { exercise: 'deadlift', one_rm: 500 },
  ],
}

describe('compareBlocks', () => {
  it('shows the change per lift in lb and percent', () => {
    expect(compareBlocks(from, to)).toEqual([
      { exercise: 'squat', from: 400, to: 420, changeLb: 20, changePercent: 5 },
      { exercise: 'bench press', from: 300, to: 292.5, changeLb: -7.5, changePercent: -2.5 },
      { exercise: 'deadlift', from: null, to: 500, changeLb: null, changePercent: null },
      { exercise: 'rdl', from: 315, to: null, changeLb: null, changePercent: null },
    ])
  })

  it('rounds the percent to one decimal', () => {
    const [row] = compareBlocks(
      { id: 1, lifts: [{ exercise: 'squat', one_rm: 300 }] },
      {
        id: 2,
        lifts: [{ exercise: 'squat', one_rm: 310 }],
      },
    )
    expect(row?.changePercent).toBe(3.3)
  })
})

describe('defaultPair', () => {
  // Blocks come newest first.
  const blocks = [{ id: 30 }, { id: 20 }, { id: 10 }]

  it('compares the newest Block with the one before it', () => {
    expect(defaultPair(blocks, null, null)).toEqual({ from: 20, to: 30 })
  })

  it('compares a chosen Block with the one before it', () => {
    expect(defaultPair(blocks, null, 20)).toEqual({ from: 10, to: 20 })
    expect(defaultPair(blocks, null, 10)).toEqual({ from: null, to: 10 })
  })

  it('keeps both choices', () => {
    expect(defaultPair(blocks, 10, 30)).toEqual({ from: 10, to: 30 })
  })
})
