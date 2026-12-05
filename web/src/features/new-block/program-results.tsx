import { Loader2 } from 'lucide-react'
import type { ReactNode } from 'react'

import type { Program } from './queries'
import { WeekCard } from './week-card'

interface Props {
  program: Program | undefined
  pending: boolean
  hasInput: boolean
  error: string | null
  /** Buttons shown above the weeks (Save, Download PDF, Copy, ...). */
  actions?: ReactNode
  heading?: string
}

export function ProgramResults({ program, pending, hasInput, error, actions, heading = 'Your Block' }: Props) {
  if (!hasInput) {
    return <p className="py-12 text-center text-muted-foreground">Enter a 1RM to see your block.</p>
  }
  if (!program) {
    if (error) return <p className="py-12 text-center text-destructive">{error}</p>
    return <Loader2 aria-label="Calculating" className="mx-auto my-12 size-6 animate-spin text-muted-foreground" />
  }

  return (
    <section aria-label="Program" aria-busy={pending} className="flex flex-col gap-4">
      <div className="flex flex-col gap-2 sm:flex-row sm:flex-wrap sm:items-center sm:justify-between">
        <h2 className="text-xl font-bold">{heading}</h2>
        <div className="flex flex-col gap-2 sm:flex-row sm:flex-wrap">{actions}</div>
      </div>
      <div className="grid grid-cols-[repeat(auto-fill,minmax(min(100%,24rem),1fr))] gap-4">
        {program.weeks.map((week) => (
          <WeekCard key={week.number} week={week} />
        ))}
      </div>
    </section>
  )
}
