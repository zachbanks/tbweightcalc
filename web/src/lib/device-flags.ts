/**
 * On/off settings that belong to one device, not the account: kept in localStorage (#82).
 * A phone at the gym can keep its screen awake while the desktop does not.
 */
import { useCallback, useSyncExternalStore } from 'react'

export const DEVICE_FLAGS = {
  /** Show debug log lines in the console. */
  debug: { key: 'tbcalc.debug', fallback: false },
  /** Keep the screen awake on the Current view. */
  keepAwake: { key: 'tbcalc.keep-awake', fallback: true },
} as const

export type DeviceFlag = keyof typeof DEVICE_FLAGS

const CHANGE_EVENT = 'tbcalc:device-flag'

export function readDeviceFlag(flag: DeviceFlag): boolean {
  const { key, fallback } = DEVICE_FLAGS[flag]
  try {
    const value = localStorage.getItem(key)
    return value === null ? fallback : value === '1'
  } catch {
    return fallback // storage blocked (private mode)
  }
}

export function writeDeviceFlag(flag: DeviceFlag, on: boolean): void {
  try {
    localStorage.setItem(DEVICE_FLAGS[flag].key, on ? '1' : '0')
  } catch {
    // Storage blocked: the change lasts until reload, which is the best this browser allows.
  }
  window.dispatchEvent(new Event(CHANGE_EVENT))
}

function subscribe(onChange: () => void) {
  window.addEventListener(CHANGE_EVENT, onChange)
  window.addEventListener('storage', onChange) // another tab changed it
  return () => {
    window.removeEventListener(CHANGE_EVENT, onChange)
    window.removeEventListener('storage', onChange)
  }
}

/** The flag and a setter; every component that reads the flag updates when it changes. */
export function useDeviceFlag(flag: DeviceFlag): [boolean, (on: boolean) => void] {
  const value = useSyncExternalStore(
    subscribe,
    () => readDeviceFlag(flag),
    () => DEVICE_FLAGS[flag].fallback,
  )
  const set = useCallback(
    (on: boolean) => {
      writeDeviceFlag(flag, on)
    },
    [flag],
  )
  return [value, set]
}
