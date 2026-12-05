import { keepPreviousData, useQuery } from '@tanstack/react-query'

import { api } from '@/api/client'
import type { components } from '@/api/schema'
import { useDebouncedValue } from '@/lib/use-debounced-value'

import type { CalculateRequest, ValidationIssue } from './request'

export type Program = components['schemas']['ProgramOut']
export type LiftCatalog = components['schemas']['LiftsOut']

const DEBOUNCE_MS = 300

/** A calculate request the API rejected; ``issues`` point at the lifts at fault. */
export class CalculateError extends Error {
  readonly issues: ValidationIssue[]

  constructor(message: string, issues: ValidationIssue[]) {
    super(message)
    this.issues = issues
  }
}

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

  const query = useQuery({
    queryKey: ['program', debounced],
    enabled: debounced !== null,
    placeholderData: keepPreviousData,
    retry: false,
    queryFn: async () => {
      if (debounced === null) throw new Error('Nothing to calculate')
      const { data, error } = await api.POST('/api/v1/programs/calculate', { body: debounced })
      if (data && typeof data !== 'string') return data
      const issues = (error as { detail?: ValidationIssue[] } | undefined)?.detail ?? []
      throw new CalculateError(issues[0]?.msg ?? 'Could not calculate the program', issues)
    },
  })
  return { ...query, request: debounced }
}
