import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { api } from '@/api/client'

import { blockKeys } from './queries'

/** The regenerate preview; fetched fresh each time the dialog opens. */
export function useRegeneratePreview(id: number, enabled: boolean) {
  return useQuery({
    queryKey: [...blockKeys.one(id), 'regenerate'],
    enabled,
    staleTime: 0,
    gcTime: 0,
    queryFn: async () => {
      const { data } = await api.GET('/api/v1/blocks/{block_id}/regenerate', {
        params: { path: { block_id: id } },
      })
      if (!data) throw new Error('Could not build the preview')
      return data
    },
  })
}

export function useRegenerateBlock() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (id: number) => {
      const { data } = await api.POST('/api/v1/blocks/{block_id}/regenerate', { params: { path: { block_id: id } } })
      if (!data) throw new Error('Could not regenerate the Block')
      return data
    },
    onSuccess: (block) => {
      queryClient.setQueryData(blockKeys.one(block.id), block)
      void queryClient.invalidateQueries({ queryKey: blockKeys.all, exact: true })
    },
  })
}
