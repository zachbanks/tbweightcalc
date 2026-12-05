import { Link } from 'react-router'

import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import type { Bar } from '@/features/bars/queries'
import { BodyweightHint } from '@/features/bodyweight/bodyweight-hint'
import type { BodyweightEntry } from '@/features/bodyweight/queries'
import { Label } from '@/components/ui/label'
import { formatWeight, liftName } from '@/lib/lifts'

import { BarPicker } from './bar-picker'
import { type LiftEntry, WEIGHTED_PULLUP } from './request'

interface Props {
  entry: LiftEntry
  /** 1RM the server resolved from the input, shown inline. */
  resolved: number | undefined
  error: string | undefined
  onChange: (entry: LiftEntry) => void
  bars: Bar[]
  /** The latest logged bodyweight, for the hint under the pull-up bodyweight. */
  latestBodyweight?: BodyweightEntry
}

/** Inputs for one lift: 1RM (or weight x reps), bar weight, and bodyweight for the weighted pull-up. */
export function LiftInputRow({ entry, resolved, error, onChange, bars, latestBodyweight }: Props) {
  const id = entry.exercise.replace(/\s+/g, '-')
  const name = liftName(entry.exercise)
  const isPullup = entry.exercise === WEIGHTED_PULLUP
  const set = (patch: Partial<LiftEntry>) => {
    onChange({ ...entry, ...patch })
  }

  return (
    <fieldset className="flex flex-col gap-2 rounded-md border bg-card p-3" aria-describedby={`${id}-status`}>
      <legend className="px-1 text-lg font-bold">{name}</legend>

      <div className="grid grid-cols-[1fr_4.5rem] gap-2">
        <Field id={`${id}-1rm`} label={isPullup ? 'Added weight' : '1RM or weight'}>
          <Input
            id={`${id}-1rm`}
            aria-label={`${name} ${isPullup ? 'added weight' : '1RM'}`}
            aria-invalid={error ? true : undefined}
            inputMode="decimal"
            autoComplete="off"
            placeholder={isPullup ? '0 = bodyweight' : 'e.g. 315'}
            value={entry.oneRm}
            onChange={(e) => {
              set({ oneRm: e.target.value })
            }}
            className="h-11 text-lg tabular-nums"
          />
        </Field>
        <Field id={`${id}-reps`} label="Reps">
          <Input
            id={`${id}-reps`}
            aria-label={`${name} reps`}
            inputMode="numeric"
            placeholder="1"
            value={entry.reps}
            onChange={(e) => {
              set({ reps: e.target.value })
            }}
            className="h-11 text-center text-lg tabular-nums"
          />
        </Field>
      </div>

      <div className="grid grid-cols-2 gap-2">
        {isPullup ? (
          <Field id={`${id}-bw`} label="Bodyweight">
            <Input
              id={`${id}-bw`}
              aria-label="Bodyweight"
              aria-describedby={`${id}-bw-hint`}
              inputMode="decimal"
              placeholder="lb"
              value={entry.bodyWeight}
              onChange={(e) => {
                set({ bodyWeight: e.target.value })
              }}
              className="h-11 tabular-nums"
            />
            <BodyweightHint id={`${id}-bw-hint`} value={entry.bodyWeight} latest={latestBodyweight} />
          </Field>
        ) : (
          <BarPicker id={id} name={name} entry={entry} bars={bars} onChange={set} />
        )}
        <p id={`${id}-status`} className="self-end pb-2 text-right text-sm" aria-live="polite">
          {error
            ? null
            : resolved !== undefined && <span className="text-muted-foreground">1RM {formatWeight(resolved)}</span>}
        </p>
      </div>
      {isPullup && (
        <Button asChild variant="link" className="h-11 w-fit px-1">
          <Link to="/bodyweight">Bodyweight log</Link>
        </Button>
      )}
      {error && (
        <p role="alert" className="text-sm text-destructive">
          {error}
        </p>
      )}
    </fieldset>
  )
}

export function Field({ id, label, children }: { id: string; label: string; children: React.ReactNode }) {
  return (
    <div className="flex flex-col gap-1">
      <Label htmlFor={id} className="text-xs text-muted-foreground">
        {label}
      </Label>
      {children}
    </div>
  )
}
