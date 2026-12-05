import { describe, expect, it } from 'vitest'

import { formatDate, today } from './dates'

describe('dates', () => {
  it('today is the local calendar date as YYYY-MM-DD', () => {
    expect(today(new Date(2026, 11, 7, 23, 30))).toBe('2026-12-07')
  })

  it('formats an ISO date for display without shifting the day', () => {
    expect(formatDate('2026-12-07')).toBe('Dec 7, 2026')
  })
})
