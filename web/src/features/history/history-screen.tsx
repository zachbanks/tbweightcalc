import { Pencil, Plus } from 'lucide-react'
import { useState } from 'react'
import { useSearchParams } from 'react-router'
import { toast } from 'sonner'

import { ConfirmDeleteButton } from '@/components/confirm-delete-button'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { latestBodyweight } from '@/features/bodyweight/latest'
import { useBodyweight } from '@/features/bodyweight/queries'
import { useLiftCatalog } from '@/features/new-block/queries'
import { bodyweightLifts } from '@/features/new-block/request'
import { formatDate, today } from '@/lib/dates'
import { formatWeight, liftName } from '@/lib/lifts'
import { useOnline } from '@/lib/use-online'

import { chartPoints, describeEntry, emptyForm, type EntryForm, formFromEntry, type OneRmEntry } from './entry'
import { EntryDialog } from './entry-dialog'
import { OneRmChart } from './one-rm-chart'
import { useDeleteEntry, useOneRmEntries } from './queries'

/** 1RM history: a chart per lift and its entries, with add, edit and delete. */
export function HistoryScreen() {
  const catalog = useLiftCatalog()
  const entries = useOneRmEntries()
  const bodyweight = useBodyweight()
  const remove = useDeleteEntry()
  const online = useOnline()
  const [params, setParams] = useSearchParams()
  const [editing, setEditing] = useState<{ form: EntryForm; id?: number } | null>(null)

  const all = entries.data ?? []
  const lift = params.get('lift') ?? all[0]?.exercise ?? 'squat'
  const name = liftName(lift)
  const mine = all.filter((e) => e.exercise === lift)
  const logged = latestBodyweight(bodyweight.data)
  // The bodyweight log first, then the last pull-up entry's bodyweight.
  const latestBodyWeight = logged?.weight ?? mine.find((e) => e.body_weight !== null)?.body_weight

  const add = () => {
    const isPullup = bodyweightLifts(catalog.data?.lifts).has(lift)
    const bodyWeight = isPullup && latestBodyWeight ? String(latestBodyWeight) : ''
    setEditing({ form: emptyForm(lift, today(), bodyWeight) })
  }

  return (
    <div className="mx-auto flex w-full max-w-2xl flex-col gap-4">
      <h1 className="text-2xl font-semibold tracking-tight">1RM History</h1>

      <div className="flex flex-col gap-1">
        <Label htmlFor="history-lift">Lift</Label>
        <Select
          value={lift}
          onValueChange={(next) => {
            setParams({ lift: next }, { replace: true })
          }}
        >
          <SelectTrigger id="history-lift" aria-label="Lift" className="h-11 w-full data-[size=default]:h-11">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {(catalog.data?.lifts ?? [{ exercise: lift }]).map(({ exercise }) => (
              <SelectItem key={exercise} value={exercise} className="h-11">
                {liftName(exercise)}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      <Card>
        <CardContent>
          {entries.isError ? (
            <p className="text-destructive">{entries.error.message}</p>
          ) : (
            <OneRmChart points={chartPoints(all, lift)} label={`${name} 1RM chart`} />
          )}
        </CardContent>
      </Card>

      <Button className="h-11 gap-2" onClick={add}>
        <Plus /> Add 1RM
      </Button>

      <ul className="flex flex-col gap-2" aria-label="1RM entries">
        {mine.map((entry) => (
          <EntryRow
            key={entry.id}
            entry={entry}
            online={online}
            onEdit={() => setEditing({ form: formFromEntry(entry), id: entry.id })}
            onDelete={() => {
              remove.mutate(entry.id, {
                onSuccess: () => toast.success(`Deleted ${name} 1RM`),
                onError: (error) => toast.error(error.message),
              })
            }}
          />
        ))}
      </ul>

      <EntryDialog
        initial={editing?.form ?? null}
        entryId={editing?.id}
        latestBodyweight={logged}
        onClose={() => setEditing(null)}
      />
    </div>
  )
}

interface RowProps {
  entry: OneRmEntry
  online: boolean
  onEdit: () => void
  onDelete: () => void
}

function EntryRow({ entry, online, onEdit, onDelete }: RowProps) {
  const date = formatDate(entry.entry_date)
  return (
    <li className="flex items-center gap-2 rounded-xl border bg-card p-2 pl-4">
      <div className="flex min-w-0 flex-1 flex-col">
        <div className="flex items-baseline gap-2">
          <span className="text-lg font-semibold tabular-nums">{formatWeight(entry.one_rm)}</span>
          <span className="text-sm text-muted-foreground">{date}</span>
        </div>
        <span className="truncate text-sm text-muted-foreground">
          {describeEntry(entry)}
          {entry.body_weight !== null &&
            ` · +${formatWeight(entry.weight)} at ${formatWeight(entry.body_weight)} bodyweight`}
          {entry.note && ` · ${entry.note}`}
        </span>
      </div>
      <Button
        variant="ghost"
        size="icon"
        className="size-11"
        aria-label={`Edit entry ${date}`}
        disabled={!online}
        onClick={onEdit}
      >
        <Pencil />
      </Button>
      <ConfirmDeleteButton
        label={`Delete entry ${date}`}
        title={`Delete the ${formatWeight(entry.one_rm)} 1RM from ${date}?`}
        description="This removes the entry from your 1RM history. You can't undo it."
        disabled={!online}
        onConfirm={onDelete}
      />
    </li>
  )
}
