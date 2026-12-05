import { today } from '@/lib/dates'
import { cn } from '@/lib/utils'

import { bodyweightHint } from './latest'
import type { BodyweightEntry } from './queries'

interface Props {
  /** Point the field's aria-describedby here. */
  id: string
  value: string
  latest: BodyweightEntry | undefined
}

/** "From your log, Dec 1, 2026" under an autofilled bodyweight field; a warning when it is old. */
export function BodyweightHint({ id, value, latest }: Props) {
  const hint = bodyweightHint(value, latest, today())
  if (!hint) return null
  return (
    <p
      id={id}
      data-stale={hint.stale}
      className={cn('text-xs', hint.stale ? 'text-amber-600 dark:text-amber-400' : 'text-muted-foreground')}
    >
      {hint.text}
    </p>
  )
}
