import { describe, expect, it } from 'vitest'

import { addLift, liftsToAdd, MAX_PRESET_LIFTS, moveLift } from './preset-lifts'

describe('moveLift', () => {
  it('moves a lift up or down', () => {
    expect(moveLift(['a', 'b', 'c'], 2, -1)).toEqual(['a', 'c', 'b'])
    expect(moveLift(['a', 'b', 'c'], 0, 1)).toEqual(['b', 'a', 'c'])
  })

  it('keeps the order at the ends', () => {
    expect(moveLift(['a', 'b'], 0, -1)).toEqual(['a', 'b'])
    expect(moveLift(['a', 'b'], 1, 1)).toEqual(['a', 'b'])
  })
})

describe('addLift', () => {
  it('adds at the end once', () => {
    expect(addLift(['squat'], 'Pin Press')).toEqual(['squat', 'Pin Press'])
    expect(addLift(['squat'], 'squat')).toEqual(['squat'])
  })

  it('stops at the most lifts a preset can have', () => {
    const full = Array.from({ length: MAX_PRESET_LIFTS }, (_, i) => `lift ${String(i)}`)
    expect(addLift(full, 'one more')).toEqual(full)
  })
})

describe('liftsToAdd', () => {
  it('lists catalog lifts not chosen yet, in catalog order', () => {
    expect(liftsToAdd(['squat', 'deadlift', 'Pin Press'], ['Pin Press'])).toEqual(['squat', 'deadlift'])
  })

  it('lists none when the preset is full', () => {
    const full = Array.from({ length: MAX_PRESET_LIFTS }, (_, i) => `lift ${String(i)}`)
    expect(liftsToAdd(['squat'], full)).toEqual([])
  })
})
