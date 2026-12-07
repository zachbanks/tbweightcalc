import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'

import type { WeekFilter } from './week-filter'

interface Props {
  weeks: number[]
  value: WeekFilter
  onChange: (filter: WeekFilter) => void
}

/** All, then one chip per Week, in equal columns that fit a 320 px screen (like the New Block weeks). */
export function WeekFilterBar({ weeks, value, onChange }: Props) {
  return (
    <ToggleGroup
      type="single"
      variant="outline"
      value={String(value)}
      onValueChange={(v) => {
        if (v) onChange(v === 'all' ? 'all' : Number(v))
      }}
      aria-label="Show week"
      className="grid w-full max-w-md"
      style={{ gridTemplateColumns: `repeat(${String(weeks.length + 1)}, minmax(0, 1fr))` }}
    >
      <ToggleGroupItem value="all" aria-label="All weeks" className="h-11 px-0">
        All
      </ToggleGroupItem>
      {weeks.map((week) => (
        <ToggleGroupItem key={week} value={String(week)} aria-label={`Week ${String(week)}`} className="h-11 px-0">
          {week}
        </ToggleGroupItem>
      ))}
    </ToggleGroup>
  )
}
