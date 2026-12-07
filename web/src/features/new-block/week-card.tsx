import type { components } from '@/api/schema'
import { Badge } from '@/components/ui/badge'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Separator } from '@/components/ui/separator'
import { formatWeight, liftName } from '@/lib/lifts'
import { cn } from '@/lib/utils'

import { STANDARD_BAR } from './request'

type Week = components['schemas']['WeekOut']
type LiftWeek = components['schemas']['LiftWeekOut']
type SetLine = components['schemas']['SetOut']

export function WeekCard({ week }: { week: Week }) {
  return (
    <Card data-testid={`week-${week.number}`} className="gap-3 overflow-hidden pt-0">
      <CardHeader
        data-slot="week-header"
        className="flex flex-row items-center justify-between bg-week py-3 text-week-foreground"
      >
        <CardTitle className="text-2xl font-bold tracking-[0.08em]">Week {week.number}</CardTitle>
        <Badge className="rounded-sm bg-week-foreground px-2 font-mono text-base font-bold text-week">
          {week.percent}%
        </Badge>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        {week.lifts.map((lift, index) => (
          <div key={lift.exercise} className="flex flex-col gap-2">
            {index > 0 && <Separator className="mb-2" />}
            <LiftBlock lift={lift} />
          </div>
        ))}
      </CardContent>
    </Card>
  )
}

type BarSets = components['schemas']['BarSetsOut']

function LiftBlock({ lift }: { lift: LiftWeek }) {
  const alternates = lift.alternates ?? []
  const bar = lift.bar_label ?? (lift.bar_weight === STANDARD_BAR ? null : `${formatWeight(lift.bar_weight)} bar`)
  return (
    <section aria-label={liftName(lift.exercise)}>
      <div className="flex items-baseline justify-between gap-2">
        <h3 className="text-base font-semibold">{liftName(lift.exercise)}</h3>
        <span className="font-mono text-xs text-muted-foreground">
          1RM {formatWeight(lift.one_rm)}
          {bar && alternates.length === 0 && ` · ${bar}`}
        </span>
      </div>
      {alternates.length === 0 ? (
        <SetList sets={lift.sets} />
      ) : (
        [lift, ...alternates].map((group, i) => <BarGroup key={i} group={group} />)
      )}
    </section>
  )
}

/** The sets on one bar of a lift with bar options, under the bar's name. */
function BarGroup({ group }: { group: BarSets }) {
  const name =
    group.bar_label ?? (group.bar_weight === STANDARD_BAR ? 'Standard bar' : `${formatWeight(group.bar_weight)} bar`)
  return (
    <div className="mt-2">
      <p className="text-xs font-semibold tracking-wide text-muted-foreground uppercase">{name}</p>
      <SetList sets={group.sets} label={name} />
    </div>
  )
}

function SetList({ sets, label }: { sets: SetLine[]; label?: string }) {
  return (
    <ol aria-label={label} className="mt-1 grid grid-cols-[max-content_max-content_1fr] gap-y-0.5">
      {sets.map((set, i) => (
        <SetRow key={i} set={set} />
      ))}
    </ol>
  )
}

function SetRow({ set }: { set: SetLine }) {
  const bodyweightOnly = set.plate_breakdown === 'Bodyweight' && set.weight <= 0
  return (
    <li
      className={cn(
        'col-span-3 grid grid-cols-subgrid items-baseline gap-x-3 rounded-sm border-l-2 border-transparent px-2 py-1 font-mono text-sm tabular-nums',
        set.is_top_set && 'border-signal bg-signal/15 py-1.5 text-base font-bold',
      )}
    >
      <span className="text-muted-foreground whitespace-nowrap">{set.set_rep}</span>
      <span className="font-semibold whitespace-nowrap">{bodyweightOnly ? 'BW' : formatWeight(set.weight)}</span>
      <span className="text-muted-foreground [overflow-wrap:anywhere]">
        {bodyweightOnly ? '' : (set.plate_breakdown ?? '')}
      </span>
    </li>
  )
}
