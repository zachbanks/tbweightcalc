import { keepPreviousData, useQuery } from '@tanstack/react-query'

import { api } from '@/api/client'
import type { components } from '@/api/schema'
import { useDebouncedValue } from '@/lib/use-debounced-value'

import { type OneRmRequest, type PlatesRequest, toolErrorMessage } from './request'

export type Plates = components['schemas']['PlatesOut']
export type OneRm = components['schemas']['OneRmOut']

const DEBOUNCE_MS = 300

/** Plates per side for the typed weight; recalculated after typing pauses. */
export function usePlates(request: PlatesRequest | null) {
  const debounced = useDebouncedValue(request, DEBOUNCE_MS)
  return useQuery({
    queryKey: ['tools', 'plates', debounced],
    enabled: debounced !== null,
    placeholderData: keepPreviousData,
    retry: false,
    queryFn: async () => {
      if (debounced === null) throw new Error('Nothing to calculate')
      const { data, error } = await api.POST('/api/v1/tools/plates', { body: debounced })
      if (data) return data
      throw new Error(toolErrorMessage(error))
    },
  })
}

/** Estimated 1RM for the typed weight x reps; recalculated after typing pauses. */
export function useOneRm(request: OneRmRequest | null) {
  const debounced = useDebouncedValue(request, DEBOUNCE_MS)
  return useQuery({
    queryKey: ['tools', 'one-rm', debounced],
    enabled: debounced !== null,
    placeholderData: keepPreviousData,
    retry: false,
    queryFn: async () => {
      if (debounced === null) throw new Error('Nothing to calculate')
      const { data, error } = await api.POST('/api/v1/tools/one-rm', { body: debounced })
      if (data) return data
      throw new Error(toolErrorMessage(error))
    },
  })
}
