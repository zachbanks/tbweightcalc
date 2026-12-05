import { useState } from 'react'
import { toast } from 'sonner'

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
import { Field } from '@/features/new-block/lift-input-row'
import { WEIGHTED_PULLUP } from '@/features/new-block/request'
import { liftName } from '@/lib/lifts'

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
  onClose: () => void
}

/** Add or edit one 1RM entry: tested, estimated (weight x reps) or adjusted (base + change). */
export function EntryDialog({ initial, entryId, onClose }: Props) {
  return (
    <Dialog
      open={initial !== null}
      onOpenChange={(open) => {
        if (!open) onClose()
      }}
    >
      <DialogContent>
        {initial && <EntryFormBody initial={initial} entryId={entryId} onClose={onClose} />}
      </DialogContent>
    </Dialog>
  )
}

function EntryFormBody({ initial, entryId, onClose }: { initial: EntryForm; entryId?: number; onClose: () => void }) {
  const [form, setForm] = useState(initial)
  const save = useSaveEntry()
  const set = (patch: Partial<EntryForm>) => {
    setForm((f) => ({ ...f, ...patch }))
  }
  const request = buildEntryRequest(form)
  const isPullup = form.exercise === WEIGHTED_PULLUP
  const name = liftName(form.exercise)
  const negative = form.change.startsWith('-')

  const submit = () => {
    if (!request) return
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
        <Field id="entry-weight" label={weightLabel}>
          <NumberInput id="entry-weight" value={form.weight} onChange={(weight) => set({ weight })} />
        </Field>
        {form.kind === 'estimated' && (
          <Field id="entry-reps" label="Reps">
            <NumberInput id="entry-reps" numeric value={form.reps} onChange={(reps) => set({ reps })} />
          </Field>
        )}
        {form.kind === 'adjusted' && (
          <Field id="entry-change" label={form.changeUnit === 'percent' ? 'Change (%)' : 'Change (lb)'}>
            <div className="flex gap-1">
              {/* Phone decimal keypads have no minus key, so the sign is a button. */}
              <Button
                type="button"
                variant="outline"
                className="size-11 shrink-0 text-lg"
                aria-label={negative ? 'Change is minus. Make it plus' : 'Change is plus. Make it minus'}
                onClick={() => set({ change: negative ? form.change.replace(/^-/, '') : `-${form.change}` })}
              >
                {negative ? '−' : '+'}
              </Button>
              <NumberInput
                id="entry-change"
                value={form.change.replace(/^-/, '')}
                onChange={(change) => set({ change: negative ? `-${change}` : change })}
              />
            </div>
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
          <Field id="entry-bw" label="Bodyweight (lb)">
            <NumberInput id="entry-bw" value={form.bodyWeight} onChange={(bodyWeight) => set({ bodyWeight })} />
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
        <Button type="submit" className="h-11" disabled={!request || save.isPending}>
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
}

function NumberInput({ id, value, onChange, numeric = false }: NumberInputProps) {
  return (
    <Input
      id={id}
      inputMode={numeric ? 'numeric' : 'decimal'}
      autoComplete="off"
      className="h-11 text-lg tabular-nums"
      value={value}
      onChange={(e) => onChange(e.target.value)}
    />
  )
}
