import { ClipboardCopy, Loader2 } from 'lucide-react'
import type { ReactNode } from 'react'
import { toast } from 'sonner'

import { Button } from '@/components/ui/button'

import type { Program } from './queries'
import { WeekCard } from './week-card'

interface Props {
  program: Program | undefined
  pending: boolean
  hasInput: boolean
  error: string | null
  /** Extra buttons (Save, Download PDF, ...) shown next to Copy for Notes. */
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

  const copy = async () => {
    await navigator.clipboard.writeText(program.text)
    toast.success('Copied for Notes')
  }

  return (
    <section aria-label="Program" aria-busy={pending} className="flex flex-col gap-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-lg font-semibold">{heading}</h2>
        <div className="flex flex-wrap gap-2">
          {actions}
          <Button variant="outline" className="h-11 gap-2" onClick={() => void copy()}>
            <ClipboardCopy /> Copy for Notes
          </Button>
        </div>
      </div>
      <div className="grid grid-cols-[repeat(auto-fill,minmax(min(100%,24rem),1fr))] gap-4">
        {program.weeks.map((week) => (
          <WeekCard key={week.number} week={week} />
        ))}
      </div>
    </section>
  )
}
