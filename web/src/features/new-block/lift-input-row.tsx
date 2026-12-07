import { Link } from 'react-router'

import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { WeightInput } from '@/components/weight-input'
import type { Bar } from '@/features/bars/queries'
import { BodyweightHint } from '@/features/bodyweight/bodyweight-hint'
import type { BodyweightEntry } from '@/features/bodyweight/queries'
import { Label } from '@/components/ui/label'
import { formatWeight, liftName } from '@/lib/lifts'
import { cn } from '@/lib/utils'

import { BarOptions } from './bar-options'
import { BarPicker } from './bar-picker'
import { type LiftEntry, WEIGHTED_PULLUP } from './request'

interface Props {
  entry: LiftEntry
  /** 1RM the server resolved from the input, shown inline. */
  resolved: number | undefined
  error: string | undefined
  onChange: (entry: LiftEntry) => void
  bars: Bar[]
  /** The latest logged bodyweight, for the hint under the bodyweight field. */
  latestBodyweight?: BodyweightEntry
  /** Loaded over bodyweight, like the weighted pull-up (the default for it). */
  bodyweight?: boolean
}

/** Inputs for one lift: 1RM (or weight x reps), bar weight, and bodyweight for bodyweight lifts. */
export function LiftInputRow({ entry, resolved, error, onChange, bars, latestBodyweight, bodyweight }: Props) {
  const id = entry.exercise.replace(/\s+/g, '-')
  const name = liftName(entry.exercise)
  const isPullup = bodyweight ?? entry.exercise === WEIGHTED_PULLUP
  const set = (patch: Partial<LiftEntry>) => {
    onChange({ ...entry, ...patch })
  }

  return (
    <fieldset className="flex min-w-0 flex-col gap-2 rounded-md border bg-card p-3" aria-describedby={`${id}-status`}>
      <legend className="px-1 text-lg font-bold">{name}</legend>

      <div className="grid grid-cols-[1fr_3.5rem] gap-2 sm:grid-cols-[1fr_4.5rem]">
        <Field id={`${id}-1rm`} label={isPullup ? 'Added weight' : '1RM or weight'}>
          <WeightInput
            id={`${id}-1rm`}
            name={`${name} ${isPullup ? 'added weight' : '1RM'}`}
            aria-label={`${name} ${isPullup ? 'added weight' : '1RM'}`}
            aria-invalid={error ? true : undefined}
            placeholder={isPullup ? '0 = bodyweight' : 'e.g. 315'}
            fallback={isPullup ? undefined : 315}
            min={isPullup ? 0 : undefined}
            value={entry.oneRm}
            onChange={(oneRm) => {
              set({ oneRm })
            }}
            inputClassName="text-lg"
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

      <div className="grid gap-2 sm:grid-cols-2">
        {isPullup ? (
          <Field id={`${id}-bw`} label="Bodyweight">
            <WeightInput
              id={`${id}-bw`}
              name="Bodyweight"
              aria-label="Bodyweight"
              aria-describedby={`${id}-bw-hint`}
              placeholder="lb"
              fallback={200}
              value={entry.bodyWeight}
              onChange={(bodyWeight) => {
                set({ bodyWeight })
              }}
            />
            <BodyweightHint id={`${id}-bw-hint`} value={entry.bodyWeight} latest={latestBodyweight} />
          </Field>
        ) : (
          <BarPicker id={id} name={`${name} bar`} entry={entry} bars={bars} onChange={set} />
        )}
        <p id={`${id}-status`} className="self-end pb-2 text-right text-sm" aria-live="polite">
          {error
            ? null
            : resolved !== undefined && <span className="text-muted-foreground">1RM {formatWeight(resolved)}</span>}
        </p>
      </div>
      {!isPullup && (
        <BarOptions
          id={id}
          name={name}
          extraBars={entry.extraBars ?? []}
          bars={bars}
          onChange={(extraBars) => {
            set({ extraBars })
          }}
        />
      )}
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

export function Field({
  id,
  label,
  className,
  children,
}: {
  id: string
  label: string
  className?: string
  children: React.ReactNode
}) {
  return (
    <div className={cn('flex flex-col gap-1', className)}>
      <Label htmlFor={id} className="text-xs text-muted-foreground">
        {label}
      </Label>
      {children}
    </div>
  )
}
