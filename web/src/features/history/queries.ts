import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { api } from '@/api/client'

import type { OneRmEntryIn } from './entry'

export const historyKeys = { all: ['one-rm-entries'] as const }

function errorDetail(error: unknown, fallback: string): string {
  const detail = (error as { detail?: unknown } | undefined)?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    const msg = (detail[0] as { msg?: unknown } | undefined)?.msg
    if (typeof msg === 'string') return msg.replace(/^Value error, /, '')
  }
  return fallback
}

/** Every 1RM entry, newest first. */
export function useOneRmEntries() {
  return useQuery({
    queryKey: historyKeys.all,
    queryFn: async () => {
      const { data } = await api.GET('/api/v1/one-rm-entries')
      if (!data) throw new Error('Could not load 1RM history')
      return data
    },
  })
}

export function useSaveEntry() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async ({ id, ...body }: OneRmEntryIn & { id?: number }) => {
      const { data, error } =
        id === undefined
          ? await api.POST('/api/v1/one-rm-entries', { body })
          : await api.PUT('/api/v1/one-rm-entries/{entry_id}', { params: { path: { entry_id: id } }, body })
      if (!data) throw new Error(errorDetail(error, 'Could not save the 1RM'))
      return data
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: historyKeys.all }),
  })
}

export function useDeleteEntry() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (id: number) => {
      const { response } = await api.DELETE('/api/v1/one-rm-entries/{entry_id}', {
        params: { path: { entry_id: id } },
      })
      if (!response.ok) throw new Error('Could not delete the 1RM')
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: historyKeys.all }),
  })
}
