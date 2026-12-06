import { ChevronLeft, ChevronRight } from 'lucide-react'

import { Button } from '@/components/ui/button'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'

import { stepWeek } from './weeks'

interface Props {
  weeks: number[]
  week: number
  percent: number
  onChange: (week: number) => void
}

/** Sticky bar: previous/next arrows around "Week 3 · 90%", then a chip per Week to jump to it. */
export function WeekBar({ weeks, week, percent, onChange }: Props) {
  const first = week === weeks[0]
  const last = week === weeks.at(-1)
  return (
    <nav
      aria-label="Weeks"
      className="sticky top-[calc(3.5rem+env(safe-area-inset-top))] z-[5] -mx-4 flex flex-col gap-2 border-b bg-background/95 px-4 py-2 backdrop-blur md:top-0 md:-mx-8 md:px-8"
    >
      <div className="flex items-center justify-between gap-2">
        <Button
          variant="outline"
          className="size-12"
          aria-label="Previous week"
          disabled={first}
          onClick={() => onChange(stepWeek(weeks, week, -1))}
        >
          <ChevronLeft className="size-6" />
        </Button>
        <h2 className="font-heading text-2xl font-bold tracking-[0.08em] uppercase" aria-live="polite">
          Week {week} <span className="text-muted-foreground">· {percent}%</span>
        </h2>
        <Button
          variant="outline"
          className="size-12"
          aria-label="Next week"
          disabled={last}
          onClick={() => onChange(stepWeek(weeks, week, 1))}
        >
          <ChevronRight className="size-6" />
        </Button>
      </div>
      <ToggleGroup
        type="single"
        variant="outline"
        value={String(week)}
        onValueChange={(value) => {
          if (value) onChange(Number(value))
        }}
        aria-label="Go to week"
        className="w-full"
      >
        {weeks.map((n) => (
          <ToggleGroupItem key={n} value={String(n)} aria-label={`Week ${String(n)}`} className="h-11 flex-1 font-mono">
            {n}
          </ToggleGroupItem>
        ))}
      </ToggleGroup>
    </nav>
  )
}
