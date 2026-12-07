import { describe, expect, it } from 'vitest'

import { shownWeeks, weekFromSearch } from './week-filter'

describe('weekFromSearch', () => {
  it('reads one of the Block weeks', () => {
    expect(weekFromSearch('3', [1, 2, 3, 4, 5, 6])).toBe(3)
  })

  it('gives all for no week, a bad week, or a week the Block does not have', () => {
    expect(weekFromSearch(null, [1, 2, 3])).toBe('all')
    expect(weekFromSearch('x', [1, 2, 3])).toBe('all')
    expect(weekFromSearch('9', [1, 2, 3])).toBe('all')
    expect(weekFromSearch('2', [3])).toBe('all')
  })
})

describe('shownWeeks', () => {
  const weeks = [{ number: 1 }, { number: 2 }, { number: 3 }]

  it('keeps every Week for all, else only the picked one', () => {
    expect(shownWeeks(weeks, 'all')).toEqual(weeks)
    expect(shownWeeks(weeks, 2)).toEqual([{ number: 2 }])
  })
})
