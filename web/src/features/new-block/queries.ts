import { keepPreviousData, useQuery } from '@tanstack/react-query'

import { api } from '@/api/client'
import type { components } from '@/api/schema'
import { useDebouncedValue } from '@/lib/use-debounced-value'

import type { CalculateRequest } from './request'

export type Program = components['schemas']['ProgramOut']
export type LiftCatalog = components['schemas']['LiftsOut']

const DEBOUNCE_MS = 300

/** Lifts the template supports and the lift presets. */
export function useLiftCatalog() {
  return useQuery({
    queryKey: ['lifts'],
    queryFn: async () => {
      const { data } = await api.GET('/api/v1/lifts')
      if (!data) throw new Error('Could not load lifts')
      return data
    },
    staleTime: Infinity,
  })
}

/** Live program for the current form; recalculated after typing pauses. */
export function useProgram(request: CalculateRequest | null) {
  const debounced = useDebouncedValue(request, DEBOUNCE_MS)

  return useQuery({
    queryKey: ['program', debounced],
    enabled: debounced !== null,
    placeholderData: keepPreviousData,
    queryFn: async () => {
      if (debounced === null) throw new Error('Nothing to calculate')
      const { data, error } = await api.POST('/api/v1/programs/calculate', { body: debounced })
      if (error) throw new Error(errorMessage(error))
      return data
    },
  })
}

function errorMessage(error: unknown): string {
  const detail = (error as { detail?: { msg?: string }[] }).detail
  return detail?.[0]?.msg ?? 'Could not calculate the program'
}
