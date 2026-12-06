import { afterEach, describe, expect, it } from 'vitest'

import { clearPendingWeek, pendingWeeks, readPendingWeek, savePendingWeek, stepWeek, weekToShow } from './weeks'

describe('stepWeek', () => {
  const weeks = [1, 2, 3, 4, 5, 6]

  it('moves to the next and previous Week', () => {
    expect(stepWeek(weeks, 3, 1)).toBe(4)
    expect(stepWeek(weeks, 3, -1)).toBe(2)
  })

  it('stops at the first and last Week', () => {
    expect(stepWeek(weeks, 6, 1)).toBe(6)
    expect(stepWeek(weeks, 1, -1)).toBe(1)
  })

  it('steps through a partial Block by its own Weeks', () => {
    expect(stepWeek([2, 4, 6], 2, 1)).toBe(4)
    expect(stepWeek([2, 4, 6], 6, -1)).toBe(4)
  })
})

describe('weekToShow', () => {
  const weeks = [1, 2, 3, 4, 5, 6]

  it('starts at the first Week', () => {
    expect(weekToShow(weeks, null, null)).toBe(1)
    expect(weekToShow([3, 5], null, null)).toBe(3)
  })

  it("uses the server's Current Week", () => {
    expect(weekToShow(weeks, 4, null)).toBe(4)
  })

  it('prefers a week that has not reached the server yet', () => {
    expect(weekToShow(weeks, 4, 5)).toBe(5)
  })

  it('ignores weeks the Block does not have', () => {
    expect(weekToShow([2, 4], 3, 9)).toBe(2)
  })
})

describe('pending weeks', () => {
  afterEach(() => {
    localStorage.clear()
  })

  it('remember a week per Block until it is sent', () => {
    savePendingWeek(1, 3)
    savePendingWeek(2, 5)

    expect(readPendingWeek(1)).toBe(3)
    expect(pendingWeeks()).toEqual([
      { blockId: 1, week: 3 },
      { blockId: 2, week: 5 },
    ])

    clearPendingWeek(1, 3)
    expect(readPendingWeek(1)).toBeNull()
    expect(readPendingWeek(2)).toBe(5)
  })

  it('keep a newer week when an older send finishes', () => {
    savePendingWeek(1, 3)
    savePendingWeek(1, 4)

    clearPendingWeek(1, 3)

    expect(readPendingWeek(1)).toBe(4)
  })

  it('survive bad stored data', () => {
    localStorage.setItem('tbcalc.pending-weeks', '{not json')

    expect(pendingWeeks()).toEqual([])
    expect(readPendingWeek(1)).toBeNull()
  })
})
