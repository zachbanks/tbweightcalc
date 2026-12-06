import { type TouchEvent, useRef } from 'react'

/** A horizontal swipe must travel this far, and further across than down, to count. */
const MIN_SWIPE_PX = 60

/**
 * Touch handlers that call ``onNext`` on a swipe to the left and ``onPrevious`` on a swipe to the right.
 * Vertical scrolling is left alone.
 */
export function useSwipe(onNext: () => void, onPrevious: () => void) {
  const start = useRef<{ x: number; y: number } | null>(null)
  return {
    onTouchStart: (event: TouchEvent) => {
      const touch = event.touches[0]
      start.current = touch ? { x: touch.clientX, y: touch.clientY } : null
    },
    onTouchEnd: (event: TouchEvent) => {
      const touch = event.changedTouches[0]
      const from = start.current
      start.current = null
      if (!touch || !from) return
      const dx = touch.clientX - from.x
      const dy = touch.clientY - from.y
      if (Math.abs(dx) < MIN_SWIPE_PX || Math.abs(dx) < Math.abs(dy) * 1.5) return
      if (dx < 0) onNext()
      else onPrevious()
    },
  }
}
