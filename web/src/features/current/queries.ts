import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect } from 'react'

import { api } from '@/api/client'
import { blockKeys, type BlockOut } from '@/features/blocks/queries'
import { log } from '@/lib/logger'
import { useOnline } from '@/lib/use-online'

import { clearPendingWeek, pendingWeeks, savePendingWeek } from './weeks'

export const currentKey = [...blockKeys.all, 'current'] as const

/** The Current Block (or the latest-start-date fallback); null when there are no Blocks. */
export function useCurrentBlock() {
  return useQuery({
    queryKey: currentKey,
    queryFn: async () => {
      const { data, response } = await api.GET('/api/v1/blocks/current')
      if (!response.ok) throw new Error('Could not load the Current Block')
      return data ?? null
    },
  })
}

type WeekResult = 'saved' | 'pending' | 'rejected'

/** PUT the week. A network failure keeps it pending (sent later); a 4xx drops it. */
async function sendWeek(blockId: number, week: number): Promise<WeekResult> {
  try {
    const { response } = await api.PUT('/api/v1/blocks/{block_id}/week', {
      params: { path: { block_id: blockId } },
      body: { week },
    })
    if (response.ok) {
      clearPendingWeek(blockId, week)
      return 'saved'
    }
    if (response.status >= 400 && response.status < 500) {
      clearPendingWeek(blockId, week)
      log.error('week.rejected', { block_id: blockId, week, status: response.status })
      return 'rejected'
    }
    log.warn('week.sync_failed', { block_id: blockId, week, status: response.status })
    return 'pending'
  } catch (error) {
    log.warn('week.sync_failed', { block_id: blockId, week, offline: !navigator.onLine }, error)
    return 'pending'
  }
}

/** Set a Block's Current Week: kept on the device first, so a change made offline survives a reload. */
export function useSetCurrentWeek() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async ({ blockId, week }: { blockId: number; week: number }) => {
      savePendingWeek(blockId, week)
      log.debug('week.changed', { block_id: blockId, week })
      return { blockId, week, result: await sendWeek(blockId, week) }
    },
    onSuccess: ({ blockId, week, result }) => {
      if (result !== 'saved') return
      const update = (block: BlockOut | null | undefined) =>
        block?.id === blockId ? { ...block, current_week: week } : block
      queryClient.setQueryData(currentKey, update)
      queryClient.setQueryData(blockKeys.one(blockId), update)
      // Read the Block again so the service worker's cache holds the new week for an offline reload.
      void queryClient.invalidateQueries({ queryKey: currentKey, refetchType: 'all' })
      void queryClient.invalidateQueries({ queryKey: blockKeys.one(blockId), refetchType: 'all' })
    },
  })
}

/** Send weeks picked offline when the device is back online (last write wins). */
export function usePendingWeekSync() {
  const online = useOnline()
  useEffect(() => {
    if (!online) return
    const pending = pendingWeeks()
    if (pending.length === 0) return
    log.info('week.sync_pending', { count: pending.length })
    void Promise.all(pending.map(({ blockId, week }) => sendWeek(blockId, week)))
  }, [online])
}

export function useMakeCurrent() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (blockId: number) => {
      const { response } = await api.PUT('/api/v1/blocks/{block_id}/current', {
        params: { path: { block_id: blockId } },
      })
      if (!response.ok) throw new Error('Could not make the Block current')
      return blockId
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: blockKeys.all })
    },
    onError: (error, blockId) => {
      log.error('block.make_current_failed', { block_id: blockId }, error)
    },
  })
}
