import { useMemo, useState } from 'react'

import { Badge } from '@/components/ui/badge'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { WeightInput } from '@/components/weight-input'
import { formatWeight } from '@/lib/lifts'

import { STANDARD_BAR } from '../new-block/request'
import { useOneRm, usePlates } from './queries'
import { buildOneRmRequest, buildPlatesRequest } from './request'

/** Quick tools: load a bar or estimate a 1RM without making a Block. */
export function ToolsScreen() {
  return (
    <div className="mx-auto flex w-full max-w-4xl flex-col gap-4">
      <h1 className="text-2xl font-semibold tracking-tight">Tools</h1>
      <div className="grid gap-4 md:grid-cols-2 md:items-start">
        <PlateCalculator />
        <OneRmEstimator />
      </div>
    </div>
  )
}

function PlateCalculator() {
  const [weight, setWeight] = useState('')
  const [bar, setBar] = useState(String(STANDARD_BAR))
  const request = useMemo(() => buildPlatesRequest(weight, bar), [weight, bar])
  const plates = usePlates(request)
  const result = request ? plates.data : undefined

  return (
    <Card role="region" aria-label="Plate calculator">
      <CardHeader>
        <CardTitle className="text-xl">Plate calculator</CardTitle>
        <CardDescription>Plates for each side of the bar</CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        <div className="grid gap-2 sm:grid-cols-2">
          <NumberField
            id="plates-weight"
            label="Total weight"
            value={weight}
            onChange={setWeight}
            placeholder="225"
            weight
          />
          <NumberField
            id="plates-bar"
            label="Bar weight"
            value={bar}
            onChange={setBar}
            placeholder={String(STANDARD_BAR)}
            weight
            min={0}
          />
        </div>
        <div aria-live="polite" aria-busy={plates.isFetching} className="flex min-h-20 flex-col gap-3">
          {request && plates.isError ? (
            <p role="alert" className="text-sm text-destructive">
              {plates.error.message}
            </p>
          ) : (
            result && (
              <>
                <ul aria-label="Plates per side" className="flex flex-wrap gap-2">
                  {result.per_side.length === 0 ? (
                    <li>
                      <Badge variant="outline" className="h-9 px-3 text-base">
                        Bar only
                      </Badge>
                    </li>
                  ) : (
                    result.per_side.map((plate, i) => (
                      <li key={i}>
                        <Badge data-testid="plate-chip" className="h-9 min-w-12 px-3 text-base tabular-nums">
                          {plate}
                        </Badge>
                      </li>
                    ))
                  )}
                </ul>
                <p className="text-sm text-muted-foreground">
                  Per side:{' '}
                  <span data-testid="plate-text" className="font-medium text-foreground tabular-nums">
                    {result.text}
                  </span>
                </p>
                {result.remainder > 0 && (
                  <p className="text-sm text-amber-600 dark:text-amber-400">
                    Loads {formatWeight(result.loaded_weight)} · {formatWeight(result.remainder)} short
                  </p>
                )}
              </>
            )
          )}
          {!request && <p className="text-sm text-muted-foreground">Enter a weight to see the plates.</p>}
        </div>
      </CardContent>
    </Card>
  )
}

function OneRmEstimator() {
  const [weight, setWeight] = useState('')
  const [reps, setReps] = useState('')
  const request = useMemo(() => buildOneRmRequest(weight, reps), [weight, reps])
  const oneRm = useOneRm(request)
  const result = request ? oneRm.data : undefined

  return (
    <Card role="region" aria-label="1RM estimator">
      <CardHeader>
        <CardTitle className="text-xl">1RM estimator</CardTitle>
        <CardDescription>Weight x reps (Epley)</CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        <div className="grid grid-cols-[1fr_5rem] gap-2">
          <NumberField
            id="one-rm-weight"
            label="Weight lifted"
            value={weight}
            onChange={setWeight}
            placeholder="315"
            weight
          />
          <NumberField id="one-rm-reps" label="Reps" value={reps} onChange={setReps} placeholder="1" integer />
        </div>
        <div aria-live="polite" aria-busy={oneRm.isFetching} className="flex min-h-20 flex-col gap-3">
          {request && oneRm.isError ? (
            <p role="alert" className="text-sm text-destructive">
              {oneRm.error.message}
            </p>
          ) : (
            result && (
              <>
                <p className="flex items-baseline gap-2">
                  <span className="text-sm text-muted-foreground">Estimated 1RM</span>
                  <span data-testid="one-rm" className="text-4xl font-semibold tracking-tight tabular-nums">
                    {formatWeight(result.one_rm)}
                  </span>
                </p>
                <table className="w-full text-sm tabular-nums">
                  <caption className="sr-only">Percentages of the 1RM</caption>
                  <tbody>
                    {result.percentages.map((row) => (
                      <tr key={row.percent} className="border-b last:border-0">
                        <th scope="row" className="py-1.5 text-left font-normal text-muted-foreground">
                          {row.percent}%
                        </th>
                        <td className="py-1.5 text-right font-medium">{formatWeight(row.weight)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </>
            )
          )}
          {!request && <p className="text-sm text-muted-foreground">Enter a weight and reps to estimate a 1RM.</p>}
        </div>
      </CardContent>
    </Card>
  )
}

interface NumberFieldProps {
  id: string
  label: string
  value: string
  onChange: (value: string) => void
  placeholder?: string
  /** Whole numbers only (reps): numeric keypad without a decimal point. */
  integer?: boolean
  /** A weight: -/+ 5 lb buttons around the input. */
  weight?: boolean
  min?: number
}

function NumberField({
  id,
  label,
  value,
  onChange,
  placeholder,
  integer = false,
  weight = false,
  min,
}: NumberFieldProps) {
  return (
    <div className="flex flex-col gap-1">
      <Label htmlFor={id} className="text-xs text-muted-foreground">
        {label}
      </Label>
      {weight ? (
        <WeightInput
          id={id}
          name={label}
          min={min}
          placeholder={placeholder}
          value={value}
          onChange={onChange}
          inputClassName="text-lg"
        />
      ) : (
        <Input
          id={id}
          inputMode={integer ? 'numeric' : 'decimal'}
          autoComplete="off"
          placeholder={placeholder}
          value={value}
          onChange={(e) => {
            onChange(e.target.value)
          }}
          className="h-11 text-lg tabular-nums"
        />
      )}
    </div>
  )
}
