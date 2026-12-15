import { describe, expect, it } from 'vitest'

import { blockDates, daysAgo, daysBetween, formatDate, today } from './dates'

describe('dates', () => {
  it('today is the local calendar date as YYYY-MM-DD', () => {
    expect(today(new Date(2026, 11, 7, 23, 30))).toBe('2026-12-07')
  })

  it('formats an ISO date for display without shifting the day', () => {
    expect(formatDate('2026-12-07')).toBe('Dec 7, 2026')
  })
})

describe('daysBetween', () => {
  it('counts calendar days from one ISO date to another', () => {
    expect(daysBetween('2026-12-01', '2026-12-05')).toBe(4)
    expect(daysBetween('2026-12-05', '2026-12-05')).toBe(0)
    expect(daysBetween('2026-12-05', '2026-12-01')).toBe(-4)
  })

  it('ignores daylight saving changes', () => {
    expect(daysBetween('2026-03-07', '2026-03-09')).toBe(2)
    expect(daysBetween('2026-10-31', '2026-11-02')).toBe(2)
  })

  it('spans months and years', () => {
    expect(daysBetween('2025-12-31', '2026-03-01')).toBe(60)
  })
})

describe('daysAgo', () => {
  it('says today, yesterday or n days ago', () => {
    expect(daysAgo(0)).toBe('today')
    expect(daysAgo(1)).toBe('yesterday')
    expect(daysAgo(4)).toBe('4 days ago')
  })

  it('handles a future date', () => {
    expect(daysAgo(-1)).toBe('tomorrow')
    expect(daysAgo(-3)).toBe('in 3 days')
  })
})

describe('blockDates', () => {
  it('says Not started with no dates', () => {
    expect(blockDates(null, null)).toBe('Not started')
  })

  it('shows the start of a running Block', () => {
    expect(blockDates('2026-01-05', null)).toBe('Started Jan 5, 2026')
  })

  it('shows the range of a finished Block', () => {
    expect(blockDates('2026-01-05', '2026-02-16')).toBe('Jan 5, 2026 – Feb 16, 2026')
  })

  it('shows only the end when the start is blank', () => {
    expect(blockDates(null, '2026-02-16')).toBe('Ended Feb 16, 2026')
  })
})
