import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { api } from '@/api/client'

import { type OutputSettings, withDefaults } from './preview'

const SETTINGS = ['settings'] as const

export function useSettings() {
  return useQuery({
    queryKey: SETTINGS,
    queryFn: async () => {
      const { data } = await api.GET('/api/v1/settings')
      if (!data) throw new Error('Could not load settings')
      return withDefaults(data)
    },
  })
}

export function useSaveSettings() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (body: OutputSettings) => {
      const { data } = await api.PUT('/api/v1/settings', { body })
      if (!data) throw new Error('Could not save settings. Check the fields.')
      return withDefaults(data)
    },
    onSuccess: (saved) => {
      queryClient.setQueryData(SETTINGS, saved)
      // Saved Blocks render their text with the settings.
      void queryClient.invalidateQueries({ queryKey: ['blocks'] })
    },
  })
}

export function useAbout() {
  return useQuery({
    queryKey: ['about'],
    queryFn: async () => {
      const { data } = await api.GET('/api/v1/about')
      if (!data) throw new Error('Could not load the app version')
      return data
    },
    staleTime: Infinity,
  })
}
