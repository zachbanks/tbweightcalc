import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { api } from '@/api/client'
import type { components } from '@/api/schema'

export type BodyweightEntry = components['schemas']['BodyweightOut']
export type BodyweightIn = components['schemas']['BodyweightIn']

const BODYWEIGHT = ['bodyweight'] as const

/** Entries newest first. */
export function useBodyweight() {
  return useQuery({
    queryKey: BODYWEIGHT,
    queryFn: async () => {
      const { data } = await api.GET('/api/v1/bodyweight')
      if (!data) throw new Error('Could not load bodyweight')
      return data
    },
  })
}

export function useSaveBodyweight() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async ({ id, ...body }: BodyweightIn & { id?: number }) => {
      const { data } =
        id === undefined
          ? await api.POST('/api/v1/bodyweight', { body })
          : await api.PUT('/api/v1/bodyweight/{entry_id}', { params: { path: { entry_id: id } }, body })
      if (!data) throw new Error('Could not save the bodyweight')
      return data
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: BODYWEIGHT }),
  })
}

export function useDeleteBodyweight() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (id: number) => {
      const { response } = await api.DELETE('/api/v1/bodyweight/{entry_id}', {
        params: { path: { entry_id: id } },
      })
      if (!response.ok) throw new Error('Could not delete the bodyweight')
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: BODYWEIGHT }),
  })
}
