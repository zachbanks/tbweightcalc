import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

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

export function useBlock(id: number) {
  return useQuery({
    queryKey: blockKeys.one(id),
    queryFn: async () => {
      const { data, response } = await api.GET('/api/v1/blocks/{block_id}', { params: { path: { block_id: id } } })
      if (response.status === 404) return null
      if (!data) throw new Error('Could not load the Block')
      return data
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
