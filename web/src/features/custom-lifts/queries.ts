import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { api } from '@/api/client'
import type { components } from '@/api/schema'
import { historyKeys } from '@/features/history/queries'

export type CustomLift = components['schemas']['ExerciseOut']
export type CustomLiftIn = components['schemas']['ExerciseIn']
export type CustomPreset = components['schemas']['LiftPresetOut']
export type CustomPresetIn = components['schemas']['LiftPresetIn']

const LIFTS = ['custom-lifts'] as const
const PRESETS = ['custom-presets'] as const
/** The New Block lift catalog, which lists custom lifts and presets too. */
const CATALOG = ['lifts'] as const

/** The API's message: a string detail, or the first validation issue's. */
export function errorDetail(error: unknown, fallback: string): string {
  const detail = (error as { detail?: unknown } | undefined)?.detail
  if (typeof detail === 'string') return detail
  const first: unknown = Array.isArray(detail) ? detail[0] : undefined
  const msg = (first as { msg?: unknown } | undefined)?.msg
  return typeof msg === 'string' ? msg.replace(/^Value error, /, '') : fallback
}

export function useCustomLifts() {
  return useQuery({
    queryKey: LIFTS,
    queryFn: async () => {
      const { data } = await api.GET('/api/v1/exercises')
      if (!data) throw new Error('Could not load your lifts')
      return data
    },
  })
}

export function useCustomPresets() {
  return useQuery({
    queryKey: PRESETS,
    queryFn: async () => {
      const { data } = await api.GET('/api/v1/lift-presets')
      if (!data) throw new Error('Could not load your presets')
      return data
    },
  })
}

function useInvalidate() {
  const queryClient = useQueryClient()
  // A rename changes presets and 1RM history too.
  return () =>
    Promise.all(
      [LIFTS, PRESETS, CATALOG, historyKeys.all].map((queryKey) => queryClient.invalidateQueries({ queryKey })),
    )
}

export function useSaveCustomLift() {
  const invalidate = useInvalidate()
  return useMutation({
    mutationFn: async ({ id, ...body }: CustomLiftIn & { id?: number }) => {
      const { data, error } =
        id === undefined
          ? await api.POST('/api/v1/exercises', { body })
          : await api.PUT('/api/v1/exercises/{exercise_id}', { params: { path: { exercise_id: id } }, body })
      if (!data) throw new Error(errorDetail(error, 'Could not save the lift'))
      return data
    },
    onSuccess: invalidate,
  })
}

export function useDeleteCustomLift() {
  const invalidate = useInvalidate()
  return useMutation({
    mutationFn: async (id: number) => {
      const { response, error } = await api.DELETE('/api/v1/exercises/{exercise_id}', {
        params: { path: { exercise_id: id } },
      })
      if (!response.ok) throw new Error(errorDetail(error, 'Could not delete the lift'))
    },
    onSuccess: invalidate,
  })
}

export function useSaveCustomPreset() {
  const invalidate = useInvalidate()
  return useMutation({
    mutationFn: async ({ id, ...body }: CustomPresetIn & { id?: number }) => {
      const { data, error } =
        id === undefined
          ? await api.POST('/api/v1/lift-presets', { body })
          : await api.PUT('/api/v1/lift-presets/{preset_id}', { params: { path: { preset_id: id } }, body })
      if (!data) throw new Error(errorDetail(error, 'Could not save the preset'))
      return data
    },
    onSuccess: invalidate,
  })
}

export function useDeleteCustomPreset() {
  const invalidate = useInvalidate()
  return useMutation({
    mutationFn: async (id: number) => {
      const { response, error } = await api.DELETE('/api/v1/lift-presets/{preset_id}', {
        params: { path: { preset_id: id } },
      })
      if (!response.ok) throw new Error(errorDetail(error, 'Could not delete the preset'))
    },
    onSuccess: invalidate,
  })
}
