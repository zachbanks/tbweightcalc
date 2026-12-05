/** localStorage key holding the login whose data is in the service worker's 'api-reads' cache. */
export const CACHE_OWNER_KEY = 'tbcalc.cache-owner'
export const API_READS_CACHE = 'api-reads'

/**
 * True when a different login signed in than the one whose reads are cached, so the cache must be purged.
 * Nothing recorded yet (first run) is not a change: the login is just recorded.
 */
export function cacheOwnerChanged(previous: string | null, current: string): boolean {
  return previous !== null && previous !== current
}
