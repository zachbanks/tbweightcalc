import { NotebookPen, Plus } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router'

import { Button } from '@/components/ui/button'
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from '@/components/ui/dropdown-menu'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import { formatDate } from '@/lib/dates'

import { useSessions } from './queries'
import { formatKindCounts, groupByWeek, KINDS, type SessionKind, type SessionOut } from './sessions'

type Filter = SessionKind | 'all'

/** "/log": every Session, newest first, grouped by week with counts by kind. */
export function LogScreen() {
  const sessions = useSessions()
  const [filter, setFilter] = useState<Filter>('all')

  return (
    <div className="mx-auto flex w-full max-w-2xl flex-col gap-4">
      <header className="flex items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold tracking-tight">Log</h1>
        <AddSessionMenu />
      </header>
      <ToggleGroup
        type="single"
        variant="outline"
        aria-label="Session kind"
        className="grid w-full grid-cols-5"
        value={filter}
        onValueChange={(value) => {
          if (value) setFilter(value as Filter)
        }}
      >
        <ToggleGroupItem value="all" className="h-11 px-0">
          All
        </ToggleGroupItem>
        {KINDS.map(({ kind, label }) => (
          <ToggleGroupItem key={kind} value={kind} className="h-11 px-0">
            {label}
          </ToggleGroupItem>
        ))}
      </ToggleGroup>
      {sessions.isPending && <p className="text-muted-foreground">Loading…</p>}
      {sessions.isError && <p className="text-destructive">{sessions.error.message}</p>}
      {sessions.data?.length === 0 && <EmptyLog />}
      {sessions.data && <WeekGroups sessions={sessions.data} filter={filter} />}
    </div>
  )
}

function AddSessionMenu() {
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button size="icon" className="size-11" aria-label="Add Session">
          <Plus />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end">
        <DropdownMenuItem asChild className="min-h-11">
          <Link to="/log/new">
            <NotebookPen /> Log Past Session
          </Link>
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}

function EmptyLog() {
  return <p className="text-muted-foreground">No Sessions yet. Tap + to log one you have done.</p>
}

function WeekGroups({ sessions, filter }: { sessions: SessionOut[]; filter: Filter }) {
  return groupByWeek(sessions).map((group) => {
    const shown = group.sessions.filter((s) => filter === 'all' || s.kind === filter)
    if (shown.length === 0) return null
    return (
      <section key={group.monday} data-testid={`week-${group.monday}`} className="flex flex-col gap-2">
        <h2 className="flex flex-wrap items-baseline justify-between gap-x-3 text-sm">
          <span className="label-caps">Week of {formatDate(group.monday)}</span>
          <span className="text-muted-foreground">{formatKindCounts(group.counts)}</span>
        </h2>
        <ul className="flex flex-col gap-2">
          {shown.map((session) => (
            <li key={session.id}>
              <SessionRow session={session} />
            </li>
          ))}
        </ul>
      </section>
    )
  })
}

const KIND_LABEL = Object.fromEntries(KINDS.map(({ kind, label }) => [kind, label])) as Record<SessionKind, string>
const WHEN = new Intl.DateTimeFormat('en-US', { weekday: 'short', month: 'short', day: 'numeric' })
const TIME = new Intl.DateTimeFormat('en-US', { hour: 'numeric', minute: '2-digit' })

function SessionRow({ session }: { session: SessionOut }) {
  // started_at is local wall-clock time with no offset, so the browser reads it as local.
  const started = new Date(session.started_at)
  const details = [
    session.week ? `Week ${String(session.week)}` : null,
    session.duration_minutes == null ? null : `${String(session.duration_minutes)} min`,
    session.effort == null ? null : `Effort ${String(session.effort)}`,
  ].filter(Boolean)
  return (
    <Link
      to={`/log/${session.id}`}
      className="flex min-h-11 flex-col gap-0.5 rounded-xl border bg-card p-3 transition-colors hover:bg-accent/40"
    >
      <span className="flex items-baseline justify-between gap-3">
        <span className="font-medium">{KIND_LABEL[session.kind]}</span>
        <span className="text-sm text-muted-foreground">
          {WHEN.format(started)} · {TIME.format(started)}
        </span>
      </span>
      {details.length > 0 && <span className="text-sm text-muted-foreground">{details.join(' · ')}</span>}
      {session.notes && <span className="truncate text-sm">{session.notes}</span>}
    </Link>
  )
}
