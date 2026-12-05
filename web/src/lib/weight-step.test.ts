import { describe, expect, it } from 'vitest'

import { stepWeight, WEIGHT_STEP } from './weight-step'

describe('stepWeight', () => {
  it('steps by 5 lb', () => {
    expect(WEIGHT_STEP).toBe(5)
    expect(stepWeight('225', 1)).toBe('230')
    expect(stepWeight('225', -1)).toBe('220')
  })

  it('keeps halves and drops float noise', () => {
    expect(stepWeight('402.5', 1)).toBe('407.5')
    expect(stepWeight('0.1', 1, { min: 0 })).toBe('5.1')
    expect(stepWeight('10.25', -1)).toBe('5.25')
  })

  it('reads surrounding spaces and a bare decimal point', () => {
    expect(stepWeight(' 200 ', 1)).toBe('205')
    expect(stepWeight('.5', 1, { min: 0 })).toBe('5.5')
    expect(stepWeight('200.', 1)).toBe('205')
  })

  it('starts an empty field from the fallback', () => {
    expect(stepWeight('', 1, { fallback: 455 })).toBe('455')
    expect(stepWeight('  ', -1, { fallback: '200' })).toBe('200')
  })

  it('starts an empty field from 5 when there is no usable fallback', () => {
    expect(stepWeight('', 1)).toBe('5')
    expect(stepWeight('', 1, { fallback: '0 = bodyweight', min: 0 })).toBe('5')
  })

  it('never goes below the minimum', () => {
    expect(stepWeight('5', -1)).toBe('5')
    expect(stepWeight('3', -1)).toBe('5')
    expect(stepWeight('3', -1, { min: 0 })).toBe('0')
    expect(stepWeight('0', -1, { min: 0 })).toBe('0')
    expect(stepWeight('', -1, { fallback: 0, min: 5 })).toBe('5')
  })

  it('cannot step an expression', () => {
    for (const text of ['300 + 5%', '225x5', 'bw', 'bw+25', '-5', '1e3', 'abc']) {
      expect(stepWeight(text, 1)).toBeNull()
    }
  })
})
