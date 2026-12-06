import { useEffect } from 'react'

import { log } from '@/lib/logger'

/** True when the browser has the Screen Wake Lock API (iOS Safari 16.4+, Chrome, Edge). */
export const WAKE_LOCK_SUPPORTED = typeof navigator !== 'undefined' && 'wakeLock' in navigator

/**
 * Keep the screen on while ``enabled`` and the page is visible. The browser drops the lock when the page
 * is hidden, so it is asked for again each time the page comes back.
 */
export function useWakeLock(enabled: boolean): void {
  useEffect(() => {
    if (!enabled || !WAKE_LOCK_SUPPORTED) return
    let sentinel: WakeLockSentinel | null = null
    let cancelled = false

    async function acquire() {
      if (document.visibilityState !== 'visible' || (sentinel && !sentinel.released)) return
      try {
        const lock = await navigator.wakeLock.request('screen')
        if (cancelled) await lock.release()
        else sentinel = lock
      } catch (error) {
        // Denied (battery saver, no user gesture yet): the screen just locks as usual.
        log.warn('wakelock.denied', {}, error)
      }
    }

    function onVisibility() {
      void acquire()
    }

    void acquire()
    document.addEventListener('visibilitychange', onVisibility)
    return () => {
      cancelled = true
      document.removeEventListener('visibilitychange', onVisibility)
      void sentinel?.release()
    }
  }, [enabled])
}
