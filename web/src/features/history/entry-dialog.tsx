import { useState } from 'react'
import { toast } from 'sonner'

import { SignedInput } from '@/components/signed-input'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import { WeightInput } from '@/components/weight-input'
import { BodyweightHint } from '@/features/bodyweight/bodyweight-hint'
import type { BodyweightEntry } from '@/features/bodyweight/queries'
import { Field } from '@/features/new-block/lift-input-row'
import { useLiftCatalog } from '@/features/new-block/queries'
import { bodyweightLifts } from '@/features/new-block/request'
import { liftName } from '@/lib/lifts'
import { useOnline } from '@/lib/use-online'

import { buildEntryRequest, type ChangeUnit, type EntryForm, type ManualKind } from './entry'
import { useSaveEntry } from './queries'

const KINDS: { value: ManualKind; label: string }[] = [
  { value: 'tested', label: 'Tested' },
  { value: 'estimated', label: 'Estimated' },
  { value: 'adjusted', label: 'Adjusted' },
]

interface Props {
  /** The form to start from; null closes the dialog. */
  initial: EntryForm | null
  entryId?: number
  /** The latest logged bodyweight, for the hint under the pull-up bodyweight. */
  latestBodyweight?: BodyweightEntry
  onClose: () => void
}

/** Add or edit one 1RM entry: tested, estimated (weight x reps) or adjusted (base + change). */
export function EntryDialog({ initial, entryId, latestBodyweight, onClose }: Props) {
  return (
    <Dialog
      open={initial !== null}
      onOpenChange={(open) => {
        if (!open) onClose()
      }}
    >
      <DialogContent>
        {initial && (
          <EntryFormBody initial={initial} entryId={entryId} latestBodyweight={latestBodyweight} onClose={onClose} />
        )}
      </DialogContent>
    </Dialog>
  )
}

function EntryFormBody({ initial, entryId, latestBodyweight, onClose }: Props & { initial: EntryForm }) {
  const [form, setForm] = useState(initial)
  const save = useSaveEntry()
  const online = useOnline()
  const set = (patch: Partial<EntryForm>) => {
    setForm((f) => ({ ...f, ...patch }))
  }
  const catalog = useLiftCatalog()
  const isPullup = bodyweightLifts(catalog.data?.lifts).has(form.exercise)
  const request = buildEntryRequest(form, isPullup)
  const name = liftName(form.exercise)

  const submit = () => {
    if (!request || !online) return
    save.mutate(
      { ...request, id: entryId },
      {
        onSuccess: () => {
          toast.success(`Saved ${name} 1RM`)
          onClose()
        },
        onError: (error) => toast.error(error.message),
      },
    )
  }

  const weightLabel =
    form.kind === 'tested'
      ? isPullup
        ? 'Added weight (lb)'
        : '1RM (lb)'
      : form.kind === 'estimated'
        ? isPullup
          ? 'Added weight (lb)'
          : 'Weight (lb)'
        : 'Base (lb)'

  return (
    <form
      className="flex flex-col gap-4"
      onSubmit={(e) => {
        e.preventDefault()
        submit()
      }}
    >
      <DialogHeader>
        <DialogTitle>
          {entryId === undefined ? 'Add' : 'Edit'} {name} 1RM
        </DialogTitle>
        <DialogDescription>Tested, estimated from a set, or adjusted from an earlier 1RM.</DialogDescription>
      </DialogHeader>

      <ToggleGroup
        type="single"
        variant="outline"
        value={form.kind}
        onValueChange={(kind) => {
          if (kind) set({ kind: kind as ManualKind })
        }}
        aria-label="Kind"
        className="grid w-full grid-cols-3"
      >
        {KINDS.map((k) => (
          <ToggleGroupItem key={k.value} value={k.value} className="h-11">
            {k.label}
          </ToggleGroupItem>
        ))}
      </ToggleGroup>

      <div className="grid grid-cols-2 gap-2">
        <Field id="entry-weight" label={weightLabel} className="col-span-2 sm:col-span-1">
          <WeightInput
            id="entry-weight"
            name={weightLabel.replace(' (lb)', '')}
            min={isPullup ? 0 : undefined}
            value={form.weight}
            onChange={(weight) => set({ weight })}
            inputClassName="text-lg"
          />
        </Field>
        {form.kind === 'estimated' && (
          <Field id="entry-reps" label="Reps">
            <NumberInput id="entry-reps" numeric value={form.reps} onChange={(reps) => set({ reps })} />
          </Field>
        )}
        {form.kind === 'adjusted' && (
          <Field id="entry-change" label={form.changeUnit === 'percent' ? 'Change (%)' : 'Change (lb)'}>
            <SignedInput id="entry-change" name="Change" value={form.change} onChange={(change) => set({ change })} />
          </Field>
        )}
        {form.kind === 'adjusted' && (
          <ToggleGroup
            type="single"
            variant="outline"
            value={form.changeUnit}
            onValueChange={(unit) => {
              if (unit) set({ changeUnit: unit as ChangeUnit })
            }}
            aria-label="Change unit"
            className="col-span-2 grid w-full grid-cols-2"
          >
            <ToggleGroupItem value="lb" className="h-11">
              lb
            </ToggleGroupItem>
            <ToggleGroupItem value="percent" className="h-11">
              %
            </ToggleGroupItem>
          </ToggleGroup>
        )}
        {isPullup && (
          <Field id="entry-bw" label="Bodyweight (lb)" className="col-span-2 sm:col-span-1">
            <WeightInput
              id="entry-bw"
              name="Bodyweight"
              aria-describedby="entry-bw-hint"
              value={form.bodyWeight}
              onChange={(bodyWeight) => set({ bodyWeight })}
              inputClassName="text-lg"
            />
            <BodyweightHint id="entry-bw-hint" value={form.bodyWeight} latest={latestBodyweight} />
          </Field>
        )}
        <Field id="entry-date" label="Date">
          <Input
            id="entry-date"
            type="date"
            className="h-11"
            value={form.date}
            onChange={(e) => set({ date: e.target.value })}
          />
        </Field>
      </div>

      <Field id="entry-note" label="Note">
        <Input
          id="entry-note"
          className="h-11"
          maxLength={500}
          placeholder="Optional"
          value={form.note}
          onChange={(e) => set({ note: e.target.value })}
        />
      </Field>

      <DialogFooter>
        <Button type="submit" className="h-11" disabled={!request || save.isPending || !online}>
          Save
        </Button>
      </DialogFooter>
    </form>
  )
}

interface NumberInputProps {
  id: string
  value: string
  onChange: (value: string) => void
  numeric?: boolean
  describedBy?: string
}

function NumberInput({ id, value, onChange, numeric = false, describedBy }: NumberInputProps) {
  return (
    <Input
      id={id}
      aria-describedby={describedBy}
      inputMode={numeric ? 'numeric' : 'decimal'}
      autoComplete="off"
      className="h-11 text-lg tabular-nums"
      value={value}
      onChange={(e) => onChange(e.target.value)}
    />
  )
}
