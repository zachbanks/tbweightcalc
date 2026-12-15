import { useState } from 'react'
import { useNavigate, useParams } from 'react-router'
import { toast } from 'sonner'

import { ConfirmDeleteButton } from '@/components/confirm-delete-button'
import { useBodyweight } from '@/features/bodyweight/queries'
import { useCurrentBlock } from '@/features/current/queries'

import { useDeleteSession, useLinkedBlock, useSession } from './queries'
import { SessionForm } from './session-form'
import { draftFrom, newDraft } from './sessions'

/** "/log/new": log a Strength Session done earlier, against the Current Block's Current Week. */
export function NewSessionScreen() {
  const current = useCurrentBlock()
  const bodyweight = useBodyweight()
  // The client makes the id, so a retried save never makes a second Session (ADR 0007).
  const [id] = useState(() => crypto.randomUUID())

  return (
    <div className="mx-auto flex w-full max-w-2xl flex-col gap-4">
      <h1 className="text-2xl font-semibold tracking-tight">Log Past Session</h1>
      {current.isPending || bodyweight.isPending ? (
        <p className="text-muted-foreground">Loading…</p>
      ) : (
        <SessionForm id={id} initial={newDraft(current.data ?? null, bodyweight.data?.[0]?.weight ?? null)} />
      )}
    </div>
  )
}

/** "/log/:sessionId": view, edit or delete a saved Session. */
export function SessionScreen() {
  const { sessionId = '' } = useParams()
  const session = useSession(sessionId)
  const block = useLinkedBlock(session.data?.block_id)
  const remove = useDeleteSession()
  const navigate = useNavigate()

  const loading = session.isPending || (session.data?.block_id != null && block.isPending)
  return (
    <div className="mx-auto flex w-full max-w-2xl flex-col gap-4">
      <header className="flex items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold tracking-tight">Strength Session</h1>
        {session.data && (
          <ConfirmDeleteButton
            label="Delete Session"
            title="Delete this Session?"
            description="It is removed from the Log on every device."
            disabled={remove.isPending}
            onConfirm={() => {
              remove.mutate(sessionId, {
                onSuccess: () => {
                  toast.success('Session deleted')
                  void navigate('/log')
                },
                onError: (error) => toast.error(error.message),
              })
            }}
          />
        )}
      </header>
      {session.isError && <p className="text-destructive">{session.error.message}</p>}
      {loading && !session.isError && <p className="text-muted-foreground">Loading…</p>}
      {session.data && !loading && <SessionForm id={sessionId} initial={draftFrom(session.data, block.data ?? null)} />}
    </div>
  )
}
