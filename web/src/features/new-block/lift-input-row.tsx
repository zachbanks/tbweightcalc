import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { liftName } from '@/lib/lifts'

import { type LiftEntry, WEIGHTED_PULLUP } from './request'

interface Props {
  entry: LiftEntry
  onChange: (entry: LiftEntry) => void
}

/** 1RM input for one lift (plus bodyweight for the weighted pull-up). Numeric keypad on phones. */
export function LiftInputRow({ entry, onChange }: Props) {
  const id = entry.exercise.replace(/\s+/g, '-')
  const isPullup = entry.exercise === WEIGHTED_PULLUP

  return (
    <div className="grid grid-cols-[1fr_7rem] items-center gap-3">
      <Label htmlFor={`${id}-1rm`} className="flex-col items-start gap-0 text-base">
        {liftName(entry.exercise)}
        {isPullup && <span className="text-xs font-normal text-muted-foreground">Total: body + added</span>}
      </Label>
      <WeightInput
        id={`${id}-1rm`}
        label={`${liftName(entry.exercise)} 1RM`}
        value={entry.oneRm}
        onChange={(oneRm) => onChange({ ...entry, oneRm })}
      />
      {isPullup && (
        <>
          <Label htmlFor={`${id}-bw`} className="text-base">
            Bodyweight
          </Label>
          <WeightInput
            id={`${id}-bw`}
            label="Bodyweight"
            value={entry.bodyWeight}
            onChange={(bodyWeight) => onChange({ ...entry, bodyWeight })}
          />
        </>
      )}
    </div>
  )
}

function WeightInput(props: { id: string; label: string; value: string; onChange: (value: string) => void }) {
  return (
    <div className="relative">
      <Input
        id={props.id}
        aria-label={props.label}
        inputMode="decimal"
        autoComplete="off"
        placeholder="0"
        value={props.value}
        onChange={(e) => props.onChange(e.target.value)}
        className="h-11 pr-9 text-right text-lg tabular-nums"
      />
      <span className="pointer-events-none absolute top-1/2 right-3 -translate-y-1/2 text-sm text-muted-foreground">
        lb
      </span>
    </div>
  )
}
