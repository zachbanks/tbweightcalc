import { act, renderHook } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { useOnline } from './use-online'

function setOnline(online: boolean) {
  vi.spyOn(navigator, 'onLine', 'get').mockReturnValue(online)
  window.dispatchEvent(new Event(online ? 'online' : 'offline'))
}

describe('useOnline', () => {
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('follows the online and offline events', () => {
    const { result } = renderHook(() => useOnline())
    expect(result.current).toBe(true)

    act(() => {
      setOnline(false)
    })
    expect(result.current).toBe(false)

    act(() => {
      setOnline(true)
    })
    expect(result.current).toBe(true)
  })

  it('starts offline when the browser is offline', () => {
    vi.spyOn(navigator, 'onLine', 'get').mockReturnValue(false)

    expect(renderHook(() => useOnline()).result.current).toBe(false)
  })
})
