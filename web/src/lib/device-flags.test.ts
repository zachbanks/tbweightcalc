import { act, renderHook } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'

import { DEVICE_FLAGS, readDeviceFlag, useDeviceFlag, writeDeviceFlag } from './device-flags'

describe('device flags', () => {
  afterEach(() => {
    localStorage.clear()
  })

  it('use their default until set', () => {
    expect(readDeviceFlag('keepAwake')).toBe(true)
    expect(readDeviceFlag('debug')).toBe(false)
  })

  it('remember a change in localStorage', () => {
    writeDeviceFlag('keepAwake', false)
    writeDeviceFlag('debug', true)

    expect(readDeviceFlag('keepAwake')).toBe(false)
    expect(readDeviceFlag('debug')).toBe(true)
    expect(localStorage.getItem(DEVICE_FLAGS.debug.key)).toBe('1')
  })

  it('update every hook that reads the flag', () => {
    const first = renderHook(() => useDeviceFlag('keepAwake'))
    const second = renderHook(() => useDeviceFlag('keepAwake'))

    act(() => {
      first.result.current[1](false)
    })

    expect(first.result.current[0]).toBe(false)
    expect(second.result.current[0]).toBe(false)
  })
})
