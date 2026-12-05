import { describe, expect, it } from 'vitest'

import { formatWeight, liftName } from './lifts'

describe('liftName', () => {
  it.each([
    ['squat', 'Squat'],
    ['bench press', 'Bench Press'],
    ['rdl', 'RDL'],
    ['weighted pullup', 'Weighted Pull-up'],
    ['pin press', 'Pin Press'],
    ['SSB Squat', 'SSB Squat'],
    ['Pin press phone', 'Pin press phone'],
  ])('%s -> %s', (exercise, name) => {
    expect(liftName(exercise)).toBe(name)
  })
})

describe('formatWeight', () => {
  it('drops .0 and keeps one decimal otherwise', () => {
    expect(formatWeight(320)).toBe('320 lb')
    expect(formatWeight(47.5)).toBe('47.5 lb')
  })
})
