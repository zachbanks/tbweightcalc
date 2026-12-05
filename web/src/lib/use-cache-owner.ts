import { useQuery } from '@tanstack/react-query'
import { useEffect } from 'react'

import { api } from '@/api/client'

import { API_READS_CACHE, CACHE_OWNER_KEY, cacheOwnerChanged } from './cache-owner'

function readOwner(): string | null {
  try {
    return localStorage.getItem(CACHE_OWNER_KEY)
  } catch {
    return null
  }
}

function writeOwner(login: string) {
  try {
    localStorage.setItem(CACHE_OWNER_KEY, login)
  } catch {
    // Storage blocked (private mode): nothing to remember.
  }
}

/**
 * Purge the service worker's 'api-reads' cache when a different login signs in, so one user never sees
 * another's cached Blocks or settings offline.
 */
export function useCacheOwner() {
  const me = useQuery({
    queryKey: ['me'],
    queryFn: async () => {
      const { data } = await api.GET('/api/v1/me')
      if (!data) throw new Error('Could not load the signed-in user')
      return data
    },
    staleTime: Infinity,
  })
  const login = me.data?.login

  useEffect(() => {
    if (!login) return
    const changed = cacheOwnerChanged(readOwner(), login)
    writeOwner(login)
    if (changed && 'caches' in window) void caches.delete(API_READS_CACHE)
  }, [login])
}

/** Renders nothing; runs {@link useCacheOwner} inside the query client. */
export function CacheOwnerGuard() {
  useCacheOwner()
  return null
}
