import { ChevronLeft, ChevronRight } from 'lucide-react'
import { useState } from 'react'

import type { components } from '@/api/schema'
import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogDescription, DialogTitle } from '@/components/ui/dialog'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import { barName } from '@/features/new-block/bar-name'
import { formatWeight, liftName } from '@/lib/lifts'
import { cn } from '@/lib/utils'

import { useSwipe } from './use-swipe'

type LiftWeek = components['schemas']['LiftWeekOut']
type SetLine = components['schemas']['SetOut']

interface Props {
  lifts: LiftWeek[]
  /** The focused Lift's exercise. Null, or a Lift not in this week, closes the view. */
  focused: string | null
  week: number
  percent: number
  /** Focus another Lift, or close with null. */
  onFocus: (exercise: string | null) => void
}

/**
 * One Lift's sets for the week, in large type: full screen on a phone, a centred panel from md up.
 * Arrows or a swipe move to the previous or next Lift of the day.
 */
export function FocusView({ lifts, focused, week, percent, onFocus }: Props) {
  const index = lifts.findIndex((l) => l.exercise === focused)
  const lift = lifts[index]
  const previous = index > 0 ? lifts[index - 1] : undefined
  const next = index >= 0 ? lifts[index + 1] : undefined
  const swipe = useSwipe(
    () => {
      if (next) onFocus(next.exercise)
    },
    () => {
      if (previous) onFocus(previous.exercise)
    },
  )
  return (
    <Dialog
      open={lift !== undefined}
      onOpenChange={(open) => {
        if (!open) onFocus(null)
      }}
    >
      <DialogContent
        className="flex h-dvh max-h-dvh w-full max-w-full flex-col gap-4 overflow-y-auto rounded-none p-5 pt-[calc(1.25rem+env(safe-area-inset-top))] sm:max-w-full md:h-auto md:max-h-[90dvh] md:max-w-xl md:rounded-xl"
        {...swipe}
      >
        {lift && <FocusBody key={lift.exercise} lift={lift} week={week} percent={percent} />}
        <div className="mt-auto grid grid-cols-2 gap-2 pb-[env(safe-area-inset-bottom)]">
          <StepButton lift={previous} direction="previous" onFocus={onFocus} />
          <StepButton lift={next} direction="next" onFocus={onFocus} />
        </div>
      </DialogContent>
    </Dialog>
  )
}

interface StepProps {
  lift: LiftWeek | undefined
  direction: 'previous' | 'next'
  onFocus: (exercise: string) => void
}

function StepButton({ lift, direction, onFocus }: StepProps) {
  const name = lift ? liftName(lift.exercise) : ''
  return (
    <Button
      variant="outline"
      className={cn('h-12 gap-1', direction === 'previous' ? 'justify-start' : 'justify-end')}
      disabled={!lift}
      aria-label={`${direction === 'previous' ? 'Previous' : 'Next'} lift`}
      onClick={() => {
        if (lift) onFocus(lift.exercise)
      }}
    >
      {direction === 'previous' && <ChevronLeft />}
      <span className="truncate">{name}</span>
      {direction === 'next' && <ChevronRight />}
    </Button>
  )
}

function FocusBody({ lift, week, percent }: { lift: LiftWeek; week: number; percent: number }) {
  const groups = [lift, ...(lift.alternates ?? [])]
  const [barIndex, setBarIndex] = useState(0)
  const group = groups[barIndex] ?? lift
  return (
    <>
      <div className="flex flex-col gap-1 pr-10">
        <DialogTitle className="font-heading text-3xl font-bold tracking-[0.04em] uppercase">
          {liftName(lift.exercise)}
        </DialogTitle>
        <DialogDescription className="font-mono">
          Week {week} · {percent}% · 1RM {formatWeight(lift.one_rm)}
        </DialogDescription>
      </div>
      {groups.length > 1 && (
        // The bar choice is for this view only; it is not saved (#82 C11).
        <ToggleGroup
          type="single"
          variant="outline"
          value={String(barIndex)}
          onValueChange={(value) => {
            if (value) setBarIndex(Number(value))
          }}
          aria-label="Bar"
          className="w-full"
        >
          {groups.map((g, i) => (
            <ToggleGroupItem key={i} value={String(i)} className="h-11 flex-1">
              {barName(g)}
            </ToggleGroupItem>
          ))}
        </ToggleGroup>
      )}
      <ol aria-label={`${liftName(lift.exercise)} sets`} className="flex flex-col gap-2">
        {group.sets.map((set, i) => (
          <BigSet key={i} set={set} />
        ))}
      </ol>
    </>
  )
}

function BigSet({ set }: { set: SetLine }) {
  const bodyweightOnly = set.plate_breakdown === 'Bodyweight' && set.weight <= 0
  return (
    <li
      className={cn(
        'flex flex-col gap-1 rounded-lg border px-4 py-3 font-mono tabular-nums',
        set.is_top_set && 'border-signal bg-signal/15',
      )}
    >
      <div className="flex items-baseline justify-between gap-3">
        <span className="text-xl text-muted-foreground">{set.set_rep}</span>
        <span className="text-4xl font-bold">{bodyweightOnly ? 'BW' : formatWeight(set.weight)}</span>
      </div>
      {!bodyweightOnly && set.plate_breakdown && (
        <span className="text-right text-lg text-muted-foreground [overflow-wrap:anywhere]">{set.plate_breakdown}</span>
      )}
    </li>
  )
}
