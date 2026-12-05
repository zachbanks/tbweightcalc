import { describe, expect, it } from 'vitest'

import { buildCalculateRequest, type LiftEntry } from './request'

const squat = (oneRm: string): LiftEntry => ({ exercise: 'squat', oneRm, bodyWeight: '' })

describe('buildCalculateRequest', () => {
  it('sends lifts with a 1RM, as numbers', () => {
    expect(buildCalculateRequest([squat('455')], 'Block 1')).toEqual({
      lifts: [{ exercise: 'squat', one_rm: 455 }],
      title: 'Block 1',
    })
  })

  it('skips lifts with no 1RM yet', () => {
    const request = buildCalculateRequest([squat('455'), { exercise: 'deadlift', oneRm: '', bodyWeight: '' }], '')

    expect(request?.lifts).toEqual([{ exercise: 'squat', one_rm: 455 }])
  })

  it('returns null when no lift has a usable 1RM', () => {
    expect(buildCalculateRequest([squat(''), squat('abc'), squat('0')], '')).toBeNull()
  })

  it('omits an empty title', () => {
    expect(buildCalculateRequest([squat('300')], '  ')).not.toHaveProperty('title')
  })

  it('adds bodyweight to the weighted pull-up', () => {
    const wpu: LiftEntry = { exercise: 'weighted pullup', oneRm: '267', bodyWeight: '200' }

    expect(buildCalculateRequest([wpu], '')?.lifts).toEqual([
      { exercise: 'weighted pullup', one_rm: 267, body_weight: 200 },
    ])
  })

  it('skips a weighted pull-up without bodyweight', () => {
    const wpu: LiftEntry = { exercise: 'weighted pullup', oneRm: '267', bodyWeight: '' }

    expect(buildCalculateRequest([wpu, squat('300')], '')?.lifts).toEqual([{ exercise: 'squat', one_rm: 300 }])
  })
})
