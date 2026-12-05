import { describe, expect, it } from 'vitest'

import { buildOneRmRequest, buildPlatesRequest, toolErrorMessage } from './request'

describe('buildPlatesRequest', () => {
  it('sends the weight and bar', () => {
    expect(buildPlatesRequest('320', '35')).toEqual({ weight: 320, bar_weight: 35 })
  })

  it('falls back to a 45 lb bar', () => {
    expect(buildPlatesRequest('225', '')).toEqual({ weight: 225, bar_weight: 45 })
    expect(buildPlatesRequest('225', 'x')).toEqual({ weight: 225, bar_weight: 45 })
  })

  it('accepts a 0 lb bar (plates only)', () => {
    expect(buildPlatesRequest('90', '0')).toEqual({ weight: 90, bar_weight: 0 })
  })

  it('returns null until there is a weight', () => {
    expect(buildPlatesRequest('', '45')).toBeNull()
    expect(buildPlatesRequest('abc', '45')).toBeNull()
  })
})

describe('buildOneRmRequest', () => {
  it('sends weight and reps', () => {
    expect(buildOneRmRequest('315', '5')).toEqual({ weight: 315, reps: 5 })
  })

  it('treats blank reps as a single', () => {
    expect(buildOneRmRequest('405', '')).toEqual({ weight: 405, reps: 1 })
  })

  it('passes out-of-range reps to the server to explain', () => {
    expect(buildOneRmRequest('315', '40')).toEqual({ weight: 315, reps: 40 })
  })

  it('returns null until weight and reps are numbers', () => {
    expect(buildOneRmRequest('', '5')).toBeNull()
    expect(buildOneRmRequest('315', 'five')).toBeNull()
  })
})

describe('toolErrorMessage', () => {
  it('shows the first API message without the pydantic prefix', () => {
    expect(toolErrorMessage({ detail: [{ loc: ['body', 'reps'], msg: 'Value error, Reps must be 1 to 30' }] })).toBe(
      'Reps must be 1 to 30',
    )
  })

  it('falls back to a generic message', () => {
    expect(toolErrorMessage(undefined)).toBe('Could not calculate')
  })
})
