import { queryOptions, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { api } from '@/api/client'
import type { components } from '@/api/schema'
import { historyKeys } from '@/features/history/queries'

export type BlockIn = components['schemas']['BlockIn']
export type BlockOut = components['schemas']['BlockOut']
export type BlockSummary = components['schemas']['BlockSummary']

export const blockKeys = {
  all: ['blocks'] as const,
  one: (id: number) => ['blocks', id] as const,
}

export function useBlocks() {
  return useQuery({
    queryKey: blockKeys.all,
    queryFn: async () => {
      const { data } = await api.GET('/api/v1/blocks')
      if (!data) throw new Error('Could not load Blocks')
      return data
    },
  })
}

/** One Block; null when it no longer exists. */
export function blockQuery(id: number) {
  return queryOptions({
    queryKey: blockKeys.one(id),
    queryFn: async () => {
      const { data, response } = await api.GET('/api/v1/blocks/{block_id}', { params: { path: { block_id: id } } })
      if (response.status === 404) return null
      if (!data) throw new Error('Could not load the Block')
      return data
    },
  })
}

export function useBlock(id: number) {
  return useQuery(blockQuery(id))
}

/** The name the title template gives an untitled Block starting on ``startDate`` (YYYY-MM-DD). */
export function useNextTitle(startDate: string) {
  return useQuery({
    queryKey: [...blockKeys.all, 'next-title', startDate],
    queryFn: async () => {
      const { data } = await api.GET('/api/v1/blocks/next-title', {
        params: { query: startDate ? { start_date: startDate } : {} },
      })
      if (!data) throw new Error('Could not load the next Block name')
      return data.title
    },
  })
}

export function useCreateBlock() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (body: BlockIn) => {
      const { data } = await api.POST('/api/v1/blocks', { body })
      if (!data) throw new Error('Could not save the Block')
      return data
    },
    onSuccess: (block) => {
      queryClient.setQueryData(blockKeys.one(block.id), block)
      void queryClient.invalidateQueries({ queryKey: blockKeys.all })
      void queryClient.invalidateQueries({ queryKey: historyKeys.all })
    },
  })
}

export type BlockDates = components['schemas']['BlockDatesIn']

/** Set a Block's start and end dates (Edit Dates, Finish Block). */
export function useSetBlockDates() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async ({ id, dates }: { id: number; dates: BlockDates }) => {
      const { response } = await api.PUT('/api/v1/blocks/{block_id}/dates', {
        params: { path: { block_id: id } },
        body: dates,
      })
      if (!response.ok) throw new Error('Could not save the dates')
      return id
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: blockKeys.all })
    },
  })
}

export function useDeleteBlock() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (id: number) => {
      const { response } = await api.DELETE('/api/v1/blocks/{block_id}', { params: { path: { block_id: id } } })
      if (!response.ok) throw new Error('Could not delete the Block')
      return id
    },
    onSuccess: (id) => {
      queryClient.removeQueries({ queryKey: blockKeys.one(id) })
      void queryClient.invalidateQueries({ queryKey: blockKeys.all })
    },
  })
}
