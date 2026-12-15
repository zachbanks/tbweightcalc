import { CalendarDays, ChevronRight, Dumbbell, Maximize2, Plus, Wrench } from 'lucide-react'
import { useState } from 'react'
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router'

import type { components } from '@/api/schema'

import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { FinishBlockButton } from '@/features/blocks/block-dates'
import type { BlockOut } from '@/features/blocks/queries'
import { LiftBlock } from '@/features/new-block/week-card'
import { NextBlockButton } from '@/features/next-block/next-block-button'
import { formatBlockDates } from '@/lib/dates'
import { useDeviceFlag } from '@/lib/device-flags'
import { liftName } from '@/lib/lifts'

import { FocusView } from './focus-view'
import { useCurrentBlock, usePendingWeekSync, useSetCurrentWeek } from './queries'
import { useSwipe } from './use-swipe'
import { useWakeLock } from './use-wake-lock'
import { WeekBar } from './week-bar'
import { readPendingWeek, stepWeek, weekToShow } from './weeks'

type LiftWeek = components['schemas']['LiftWeekOut']

/** "/": the Current Block at its Current Week, for use at the gym (#82). */
export function CurrentScreen() {
  const current = useCurrentBlock()
  const [keepAwake] = useDeviceFlag('keepAwake')
  usePendingWeekSync()
  useWakeLock(keepAwake && Boolean(current.data))

  if (current.isPending) return <p className="text-muted-foreground">Loading…</p>
  if (current.isError) return <p className="text-destructive">{current.error.message}</p>
  return (
    <>
      {/* Keyed by Block, so switching the Current Block resets the shown week. */}
      {current.data ? <CurrentBlock key={current.data.id} block={current.data} /> : <EmptyState />}
      <ToolsLink />
    </>
  )
}

/** The phone tab bar has no Tools tab (Log took it), so the Current view links to Tools. */
function ToolsLink() {
  return (
    <Button asChild variant="ghost" className="mx-auto mt-4 flex h-11 w-fit gap-1.5 md:hidden">
      <Link to="/tools">
        <Wrench /> Tools
      </Link>
    </Button>
  )
}

function CurrentBlock({ block }: { block: BlockOut }) {
  const weeks = block.program.weeks.map((w) => w.number)
  const [week, changeWeek] = useWeek(block, weeks)
  const swipe = useSwipeWeeks(weeks, week, changeWeek)
  const { lift: focused, focus } = useFocusParam()

  const shown = block.program.weeks.find((w) => w.number === week) ?? block.program.weeks[0]
  if (!shown) return null

  return (
    <div className="mx-auto flex w-full max-w-5xl flex-col gap-4">
      <BlockHeader block={block} />

      <WeekBar weeks={weeks} week={week} percent={shown.percent} onChange={changeWeek} />

      <ul aria-label={`Week ${String(week)} lifts`} className="grid gap-3 md:grid-cols-2" {...swipe}>
        {shown.lifts.map((lift) => (
          <li key={lift.exercise}>
            <LiftCard
              lift={lift}
              onFocus={() => {
                focus(lift.exercise)
              }}
            />
          </li>
        ))}
      </ul>

      {week === weeks.at(-1) && <LastWeekCard block={block} />}

      <FocusView lifts={shown.lifts} focused={focused} week={week} percent={shown.percent} onFocus={focus} />
    </div>
  )
}

/**
 * The focused Lift lives in the ``lift`` search param (#82 C14), so a reload keeps it. Opening adds one
 * history entry and switching Lifts replaces it, so Back (or the phone's back gesture) closes the view.
 */
function useFocusParam() {
  const [search, setSearch] = useSearchParams()
  const location = useLocation()
  const navigate = useNavigate()
  const lift = search.get('lift')
  function focus(exercise: string | null) {
    const opened = (location.state as { focusOpened?: boolean } | null)?.focusOpened === true
    if (exercise === null) {
      if (opened) void navigate(-1)
      else setSearch({}, { replace: true })
      return
    }
    setSearch({ lift: exercise }, { replace: lift !== null, state: { focusOpened: lift === null || opened } })
  }
  return { lift, focus }
}

function LastWeekCard({ block }: { block: BlockOut }) {
  return (
    <Card className="flex flex-col items-center gap-3 p-6 text-center">
      <p className="text-muted-foreground">Last week of this Block.</p>
      <div className="flex flex-wrap justify-center gap-2">
        <FinishBlockButton block={block} />
        <NextBlockButton block={block} />
      </div>
    </Card>
  )
}

function BlockHeader({ block }: { block: BlockOut }) {
  return (
    <header className="flex items-start justify-between gap-3">
      <div className="flex min-w-0 flex-col">
        <h1 className="truncate text-2xl font-semibold tracking-tight">{block.title}</h1>
        <p className="flex items-center gap-1.5 text-sm text-muted-foreground">
          <CalendarDays className="size-4" /> {formatBlockDates(block.start_date, block.end_date)}
        </p>
      </div>
      <Button asChild variant="ghost" className="h-11 shrink-0 gap-1">
        <Link to={`/blocks/${String(block.id)}`}>
          Details <ChevronRight />
        </Link>
      </Button>
    </header>
  )
}

/** A Lift's sets for the week. Tapping the card or Focus opens the focus view. */
function LiftCard({ lift, onFocus }: { lift: LiftWeek; onFocus: () => void }) {
  return (
    <Card className="cursor-pointer gap-2 p-4 transition-colors hover:bg-accent/40" onClick={onFocus}>
      <LiftBlock lift={lift} />
      <Button
        variant="outline"
        className="h-11 gap-2 self-end"
        aria-label={`Focus ${liftName(lift.exercise)}`}
        onClick={(event) => {
          event.stopPropagation()
          onFocus()
        }}
      >
        <Maximize2 /> Focus
      </Button>
    </Card>
  )
}

/** The shown week; changing it also saves it as the Block's Current Week. */
function useWeek(block: BlockOut, weeks: number[]): [number, (week: number) => void] {
  const [week, setWeek] = useState(() => weekToShow(weeks, block.current_week, readPendingWeek(block.id)))
  const setCurrentWeek = useSetCurrentWeek()
  function changeWeek(next: number) {
    if (next === week) return
    setWeek(next)
    setCurrentWeek.mutate({ blockId: block.id, week: next })
  }
  return [week, changeWeek]
}

function useSwipeWeeks(weeks: number[], week: number, onChange: (week: number) => void) {
  return useSwipe(
    () => {
      onChange(stepWeek(weeks, week, 1))
    },
    () => {
      onChange(stepWeek(weeks, week, -1))
    },
  )
}

function EmptyState() {
  return (
    <Card className="mx-auto flex w-full max-w-xl flex-col items-center gap-3 p-10 text-center">
      <Dumbbell className="size-8 text-muted-foreground" />
      <h1 className="text-xl font-semibold">No Current Block</h1>
      <p className="text-muted-foreground">Make a Block, and its weeks show here.</p>
      <Button asChild className="h-11 gap-2">
        <Link to="/new">
          <Plus /> Make a Block
        </Link>
      </Button>
    </Card>
  )
}
