import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { api } from '@/api/client'
import { blockQuery } from '@/features/blocks/queries'

import type { SessionIn } from './sessions'

const SESSIONS = ['sessions'] as const

/** Every Session, newest first. */
export function useSessions() {
  return useQuery({
    queryKey: SESSIONS,
    queryFn: async () => {
      const { data } = await api.GET('/api/v1/sessions')
      if (!data) throw new Error('Could not load your Sessions')
      return data
    },
  })
}

export function useSession(id: string) {
  return useQuery({
    queryKey: [...SESSIONS, id],
    queryFn: async () => {
      const { data } = await api.GET('/api/v1/sessions/{session_id}', { params: { path: { session_id: id } } })
      if (!data) throw new Error('Session not found')
      return data
    },
  })
}

/** Save a Session under its client-made id (an upsert; the newer updated_at wins on the server). */
export function useSaveSession() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async ({ id, body }: { id: string; body: SessionIn }) => {
      const { data } = await api.PUT('/api/v1/sessions/{session_id}', { params: { path: { session_id: id } }, body })
      if (!data) throw new Error('Could not save the Session')
      return data
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: SESSIONS }),
  })
}

export function useDeleteSession() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (id: string) => {
      const { response } = await api.DELETE('/api/v1/sessions/{session_id}', {
        params: { path: { session_id: id } },
      })
      if (!response.ok) throw new Error('Could not delete the Session')
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: SESSIONS }),
  })
}

/** The Block a saved Session links to; null while loading or when it was deleted. */
export function useLinkedBlock(blockId: number | null | undefined) {
  return useQuery({ ...blockQuery(blockId ?? 0), enabled: blockId != null })
}
