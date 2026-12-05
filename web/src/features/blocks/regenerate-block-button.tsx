import { ArrowRight, Loader2, RefreshCw } from 'lucide-react'
import { useState } from 'react'
import { toast } from 'sonner'

import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog'
import { liftName } from '@/lib/lifts'
import { useOnline } from '@/lib/use-online'

import { describeSet, groupChangesByWeek, type SetChange } from './diff'
import type { BlockOut } from './queries'
import { useRegenerateBlock, useRegeneratePreview } from './regenerate-queries'

/** Rebuild the Block with the current math. Shows the changed sets first; Replace saves, Cancel keeps the snapshot. */
export function RegenerateBlockButton({ block }: { block: BlockOut }) {
  const [open, setOpen] = useState(false)
  const online = useOnline()
  const preview = useRegeneratePreview(block.id, open)
  const regenerate = useRegenerateBlock()
  const changes = preview.data?.changes ?? []

  const replace = () => {
    regenerate.mutate(block.id, {
      onSuccess: () => {
        setOpen(false)
        toast.success(`Regenerated ${block.title}`)
      },
      onError: (error) => toast.error(error.message),
    })
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button variant="outline" className="h-11 gap-2" disabled={!online}>
          <RefreshCw /> Regenerate
        </Button>
      </DialogTrigger>
      <DialogContent className="flex max-h-[85dvh] flex-col">
        <DialogHeader>
          <DialogTitle>Regenerate {block.title}?</DialogTitle>
          <DialogDescription>
            This builds the Block again with the current math. Check the changes, then replace the saved program.
          </DialogDescription>
        </DialogHeader>
        <div className="min-h-0 flex-1 overflow-y-auto" aria-live="polite">
          {preview.isPending && <Loader2 aria-label="Loading" className="mx-auto my-6 size-6 animate-spin" />}
          {preview.error && <p className="text-destructive">{preview.error.message}</p>}
          {preview.data && (
            <div className="flex flex-col gap-3 text-sm">
              <p className="text-muted-foreground">
                Math version {preview.data.previous_core_version} → {preview.data.core_version}.{' '}
                {changes.length === 0
                  ? 'No sets change.'
                  : `${String(changes.length)} ${changes.length === 1 ? 'set changes' : 'sets change'}.`}
              </p>
              <ChangeList changes={changes} />
            </div>
          )}
        </div>
        <DialogFooter>
          <DialogClose asChild>
            <Button variant="outline" className="h-11">
              Cancel
            </Button>
          </DialogClose>
          <Button className="h-11" disabled={!preview.data || regenerate.isPending || !online} onClick={replace}>
            Replace
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

function ChangeList({ changes }: { changes: SetChange[] }) {
  return groupChangesByWeek(changes).map(({ week, changes: weekChanges }) => (
    <section key={week} aria-label={`Week ${String(week)} changes`} className="flex flex-col gap-1">
      <h3 className="font-semibold">Week {week}</h3>
      <ul className="flex flex-col gap-1">
        {weekChanges.map((change) => (
          <li
            key={`${change.exercise}-${String(change.set_number)}`}
            className="flex flex-col rounded-md border px-3 py-2"
          >
            <span className="font-medium">
              {liftName(change.exercise)} · Set {change.set_number}
            </span>
            <span className="flex flex-wrap items-center gap-x-2 font-mono tabular-nums">
              <span className="text-muted-foreground line-through">{describeSet(change.before)}</span>
              <ArrowRight aria-label="becomes" className="size-4" />
              <span>{describeSet(change.after)}</span>
            </span>
          </li>
        ))}
      </ul>
    </section>
  ))
}
