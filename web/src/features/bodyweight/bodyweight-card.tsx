import { ChevronRight, Save } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router'
import { toast } from 'sonner'

import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { formatDate, today } from '@/lib/dates'
import { formatWeight } from '@/lib/lifts'
import { cn } from '@/lib/utils'
import { useOnline } from '@/lib/use-online'

import { bodyweightAge, entryOn, latestBodyweight } from './latest'
import { useBodyweight, useSaveBodyweight } from './queries'

/** Settings: the current bodyweight and when it was logged. Saving logs it for today (or updates today's entry). */
export function BodyweightCard() {
  const entries = useBodyweight()
  const save = useSaveBodyweight()
  const online = useOnline()
  const [weight, setWeight] = useState('')
  const latest = latestBodyweight(entries.data)
  const age = latest && bodyweightAge(latest, today())
  const value = Number(weight)
  const valid = weight.trim() !== '' && Number.isFinite(value) && value > 0

  const submit = () => {
    if (!valid || !online) return
    const date = today()
    save.mutate(
      { id: entryOn(entries.data, date)?.id, measured_on: date, weight: value },
      {
        onSuccess: (saved) => {
          toast.success(`Saved ${formatWeight(saved.weight)}`)
          setWeight('')
        },
        onError: (error) => toast.error(error.message),
      },
    )
  }

  return (
    <Card role="region" aria-label="Bodyweight">
      <CardHeader>
        <CardTitle>Bodyweight</CardTitle>
        <CardDescription>Fills in the weighted pull-up everywhere. Saving logs it for today.</CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        <div aria-live="polite" data-testid="current-bodyweight">
          {entries.isError ? (
            <p role="alert" className="text-destructive">
              Could not load your bodyweight. {entries.error.message}
            </p>
          ) : latest && age ? (
            <>
              <p className="text-2xl font-semibold tabular-nums">{formatWeight(latest.weight)}</p>
              <p
                data-stale={age.stale}
                className={cn('text-sm', age.stale ? 'text-amber-600 dark:text-amber-400' : 'text-muted-foreground')}
              >
                Updated {formatDate(latest.measured_on)} ({age.ago})
              </p>
            </>
          ) : (
            entries.data && <p className="text-muted-foreground">No bodyweight logged yet.</p>
          )}
        </div>
        <form
          className="grid grid-cols-[1fr_auto] items-end gap-2"
          onSubmit={(e) => {
            e.preventDefault()
            submit()
          }}
        >
          <div className="flex flex-col gap-1">
            <Label htmlFor="settings-bodyweight">Bodyweight (lb)</Label>
            <Input
              id="settings-bodyweight"
              className="h-11 tabular-nums"
              inputMode="decimal"
              autoComplete="off"
              placeholder={latest ? String(latest.weight) : '200'}
              value={weight}
              onChange={(e) => {
                setWeight(e.target.value)
              }}
            />
          </div>
          <Button
            type="submit"
            className="h-11 gap-2"
            aria-label="Save bodyweight"
            disabled={save.isPending || !valid || !online}
          >
            <Save /> Save
          </Button>
        </form>
        <Button asChild variant="outline" className="h-11 w-full justify-between">
          <Link to="/bodyweight">
            Bodyweight log <ChevronRight />
          </Link>
        </Button>
      </CardContent>
    </Card>
  )
}
