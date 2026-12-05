import { describe, expect, it } from 'vitest'

import { CUSTOM, matchingPreset } from './presets'

const PRESETS = [
  { key: 'classic', exercises: ['squat', 'bench press', 'deadlift'] },
  { key: 'custom-1', exercises: ['Pin Press', 'weighted pullup'] },
]

describe('matchingPreset', () => {
  it('matches the lifts exactly', () => {
    expect(matchingPreset(PRESETS, ['Pin Press', 'weighted pullup'])).toBe('custom-1')
  })

  it('matches a preset plus the weighted pull-up', () => {
    expect(matchingPreset(PRESETS, ['squat', 'bench press', 'deadlift', 'weighted pullup'])).toBe('classic')
  })

  it('is Custom for other lifts', () => {
    expect(matchingPreset(PRESETS, ['Pin Press'])).toBe(CUSTOM)
  })
})
