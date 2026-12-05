import { useState } from 'react'
import { Link } from 'react-router'

import { Label } from '@/components/ui/label'
import { WeightInput } from '@/components/weight-input'
import { Select, SelectContent, SelectItem, SelectSeparator, SelectTrigger, SelectValue } from '@/components/ui/select'
import type { Bar } from '@/features/bars/queries'
import { formatWeight } from '@/lib/lifts'

import { type LiftEntry, STANDARD_BAR } from './request'

const STANDARD = 'standard'
const OTHER = 'other'

interface Props {
  id: string
  name: string
  entry: LiftEntry
  bars: Bar[]
  onChange: (patch: Partial<LiftEntry>) => void
}

/** Standard bar, a named bar, or any other weight. */
export function BarPicker({ id, name, entry, bars, onChange }: Props) {
  const named = bars.find((bar) => bar.name === entry.barLabel)
  const [other, setOther] = useState(!named && entry.barWeight !== String(STANDARD_BAR))
  const value = named ? `bar:${String(named.id)}` : other ? OTHER : STANDARD

  const pick = (next: string) => {
    setOther(next === OTHER)
    if (next === STANDARD) onChange({ barWeight: String(STANDARD_BAR), barLabel: '' })
    else if (next === OTHER) onChange({ barLabel: '' })
    else {
      const bar = bars.find((b) => `bar:${String(b.id)}` === next)
      if (bar) onChange({ barWeight: String(bar.weight), barLabel: bar.name })
    }
  }

  return (
    <div className="flex flex-col gap-1">
      <Label htmlFor={`${id}-bar`} className="text-xs text-muted-foreground">
        Bar
      </Label>
      <div className="flex flex-wrap gap-2">
        <Select value={value} onValueChange={pick}>
          <SelectTrigger
            id={`${id}-bar`}
            aria-label={`${name} bar`}
            className="h-11 min-w-36 flex-1 data-[size=default]:h-11"
          >
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={STANDARD} className="h-11">
              Standard {formatWeight(STANDARD_BAR)}
            </SelectItem>
            {bars.map((bar) => (
              <SelectItem key={bar.id} value={`bar:${String(bar.id)}`} className="h-11">
                {bar.name} {formatWeight(bar.weight)}
              </SelectItem>
            ))}
            <SelectItem value={OTHER} className="h-11">
              Other weight
            </SelectItem>
            <SelectSeparator />
            <Link
              to="/bars"
              className="flex h-11 items-center px-2 text-sm text-muted-foreground hover:text-foreground"
            >
              Manage bars
            </Link>
          </SelectContent>
        </Select>
        {other && (
          <WeightInput
            aria-label={`${name} bar weight`}
            name={`${name} bar weight`}
            min={0}
            fallback={STANDARD_BAR}
            value={entry.barWeight}
            onChange={(barWeight) => {
              onChange({ barWeight })
            }}
            className="min-w-40 flex-1"
          />
        )}
      </div>
    </div>
  )
}
