import { Pencil, Plus } from 'lucide-react'
import { useState } from 'react'
import { toast } from 'sonner'

import { ConfirmDeleteButton } from '@/components/confirm-delete-button'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { formatDate, today } from '@/lib/dates'
import { formatWeight } from '@/lib/lifts'
import { useOnline } from '@/lib/use-online'

import { type BodyweightEntry, useBodyweight, useDeleteBodyweight, useSaveBodyweight } from './queries'

/** Log dated bodyweights. New Block uses the latest one for the weighted pull-up. */
export function BodyweightScreen() {
  const entries = useBodyweight()
  const remove = useDeleteBodyweight()
  const online = useOnline()
  const [editing, setEditing] = useState<BodyweightEntry | null>(null)

  return (
    <div className="mx-auto flex w-full max-w-2xl flex-col gap-4">
      <h1 className="text-2xl font-semibold tracking-tight">Bodyweight</h1>
      <BodyweightForm
        key={editing?.id ?? 'new'}
        entry={editing}
        onDone={() => {
          setEditing(null)
        }}
      />
      <ul className="flex flex-col gap-2" aria-label="Bodyweight entries">
        {entries.isError && (
          <li role="alert" className="text-destructive">
            Could not load your bodyweight log. {entries.error.message}
          </li>
        )}
        {entries.data?.length === 0 && <li className="text-muted-foreground">No entries yet.</li>}
        {entries.data?.map((entry) => {
          const label = `${formatWeight(entry.weight)} on ${formatDate(entry.measured_on)}`
          return (
            <li key={entry.id} className="flex items-center gap-2 rounded-xl border bg-card p-2 pl-4">
              <span className="flex-1 text-muted-foreground">{formatDate(entry.measured_on)}</span>
              <span className="font-medium tabular-nums">{formatWeight(entry.weight)}</span>
              <Button
                variant="ghost"
                size="icon"
                className="size-11"
                aria-label={`Edit ${label}`}
                disabled={!online}
                onClick={() => {
                  setEditing(entry)
                }}
              >
                <Pencil />
              </Button>
              <ConfirmDeleteButton
                label={`Delete ${label}`}
                title={`Delete ${label}?`}
                description="This removes the entry from your bodyweight log. You can't undo it."
                disabled={!online}
                onConfirm={() => {
                  remove.mutate(entry.id, {
                    onSuccess: () => toast.success(`Deleted ${label}`),
                    onError: (error) => toast.error(error.message),
                  })
                }}
              />
            </li>
          )
        })}
      </ul>
    </div>
  )
}

function BodyweightForm({ entry, onDone }: { entry: BodyweightEntry | null; onDone: () => void }) {
  const save = useSaveBodyweight()
  const online = useOnline()
  const [measuredOn, setMeasuredOn] = useState(entry?.measured_on ?? today())
  const [weight, setWeight] = useState(entry ? String(entry.weight) : '')
  const value = Number(weight)
  const valid = weight.trim() !== '' && value > 0

  const submit = () => {
    save.mutate(
      { id: entry?.id, measured_on: measuredOn || null, weight: value },
      {
        onSuccess: (saved) => {
          toast.success(`Saved ${formatWeight(saved.weight)}`)
          setWeight('')
          onDone()
        },
        onError: (error) => toast.error(error.message),
      },
    )
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>{entry ? 'Edit entry' : 'Log bodyweight'}</CardTitle>
        <CardDescription>New Block uses your latest bodyweight for the weighted pull-up.</CardDescription>
      </CardHeader>
      <CardContent>
        <form
          className="grid grid-cols-2 items-end gap-2 sm:grid-cols-[1fr_8rem_auto]"
          onSubmit={(e) => {
            e.preventDefault()
            submit()
          }}
        >
          <div className="flex flex-col gap-1">
            <Label htmlFor="bodyweight-date">Date</Label>
            <Input
              id="bodyweight-date"
              type="date"
              className="h-11"
              value={measuredOn}
              onChange={(e) => {
                setMeasuredOn(e.target.value)
              }}
            />
          </div>
          <div className="flex flex-col gap-1">
            <Label htmlFor="bodyweight-weight">Bodyweight (lb)</Label>
            <Input
              id="bodyweight-weight"
              className="h-11 tabular-nums"
              inputMode="decimal"
              autoComplete="off"
              value={weight}
              onChange={(e) => {
                setWeight(e.target.value)
              }}
              placeholder="200"
            />
          </div>
          <div className="col-span-2 flex gap-2 sm:col-span-1">
            <Button type="submit" className="h-11 flex-1 gap-2" disabled={save.isPending || !valid || !online}>
              <Plus /> {entry ? 'Save' : 'Add'}
            </Button>
            {entry && (
              <Button type="button" variant="outline" className="h-11" onClick={onDone}>
                Cancel
              </Button>
            )}
          </div>
        </form>
      </CardContent>
    </Card>
  )
}
