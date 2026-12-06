import { useState } from 'react'

import type { components } from '@/api/schema'
import { Dialog, DialogContent, DialogDescription, DialogTitle } from '@/components/ui/dialog'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import { barName } from '@/features/new-block/bar-name'
import { formatWeight, liftName } from '@/lib/lifts'
import { cn } from '@/lib/utils'

type LiftWeek = components['schemas']['LiftWeekOut']
type SetLine = components['schemas']['SetOut']

interface Props {
  lift: LiftWeek | undefined
  week: number
  percent: number
  onClose: () => void
}

/** One Lift's sets for the week, in large type: full screen on a phone, a centred panel from md up. */
export function FocusView({ lift, week, percent, onClose }: Props) {
  return (
    <Dialog
      open={lift !== undefined}
      onOpenChange={(open) => {
        if (!open) onClose()
      }}
    >
      <DialogContent className="flex h-dvh max-h-dvh w-full max-w-full flex-col gap-4 overflow-y-auto rounded-none p-5 pt-[calc(1.25rem+env(safe-area-inset-top))] sm:max-w-full md:h-auto md:max-h-[90dvh] md:max-w-xl md:rounded-xl">
        {lift && <FocusBody key={lift.exercise} lift={lift} week={week} percent={percent} />}
      </DialogContent>
    </Dialog>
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
