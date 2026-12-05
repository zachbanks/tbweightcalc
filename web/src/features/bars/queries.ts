import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { api } from '@/api/client'
import type { components } from '@/api/schema'

export type Bar = components['schemas']['BarOut']
export type BarIn = components['schemas']['BarIn']

const BARS = ['bars'] as const

function errorDetail(error: unknown, fallback: string): string {
  const detail = (error as { detail?: unknown } | undefined)?.detail
  return typeof detail === 'string' ? detail : fallback
}

export function useBars() {
  return useQuery({
    queryKey: BARS,
    queryFn: async () => {
      const { data } = await api.GET('/api/v1/bars')
      if (!data) throw new Error('Could not load bars')
      return data
    },
  })
}

export function useSaveBar() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async ({ id, ...body }: BarIn & { id?: number }) => {
      const { data, error } =
        id === undefined
          ? await api.POST('/api/v1/bars', { body })
          : await api.PUT('/api/v1/bars/{bar_id}', { params: { path: { bar_id: id } }, body })
      if (!data) throw new Error(errorDetail(error, 'Could not save the bar'))
      return data
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: BARS }),
  })
}

export function useDeleteBar() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (id: number) => {
      const { response } = await api.DELETE('/api/v1/bars/{bar_id}', { params: { path: { bar_id: id } } })
      if (!response.ok) throw new Error('Could not delete the bar')
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: BARS }),
  })
}
