import { Check, ClipboardCopy, Loader2 } from 'lucide-react'
import { useMemo, useState } from 'react'
import { toast } from 'sonner'

import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Toggle } from '@/components/ui/toggle'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'

import { LiftInputRow } from './lift-input-row'
import { type LiftCatalog, useLiftCatalog, useProgram } from './queries'
import { buildCalculateRequest, type LiftEntry, WEIGHTED_PULLUP } from './request'
import { WeekCard } from './week-card'

const DEFAULT_PRESET = 'classic'

export function NewBlockScreen() {
  const catalog = useLiftCatalog()
  const [presetKey, setPresetKey] = useState(DEFAULT_PRESET)
  const [withPullup, setWithPullup] = useState(true)
  const [values, setValues] = useState<Record<string, LiftEntry>>({})
  const [title, setTitle] = useState('')

  const entries = useMemo(
    () => selectedExercises(catalog.data, presetKey, withPullup).map((e) => values[e] ?? emptyEntry(e)),
    [catalog.data, presetKey, withPullup, values],
  )
  const request = useMemo(() => buildCalculateRequest(entries, title), [entries, title])
  const program = useProgram(request)

  const update = (entry: LiftEntry) => setValues((v) => ({ ...v, [entry.exercise]: entry }))

  return (
    <div className="mx-auto grid w-full max-w-6xl gap-6 lg:grid-cols-[22rem_1fr] lg:items-start">
      <Card className="lg:sticky lg:top-6">
        <CardHeader>
          <CardTitle className="text-xl">New Block</CardTitle>
          <CardDescription>Max Strength · enter your 1RMs</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-5">
          <ToggleGroup
            type="single"
            variant="outline"
            value={presetKey}
            onValueChange={(key) => key && setPresetKey(key)}
            aria-label="Lift preset"
            className="w-full"
          >
            {catalog.data?.presets.map((preset) => (
              <ToggleGroupItem key={preset.key} value={preset.key} className="h-11 flex-1 px-2 text-xs sm:text-sm">
                {preset.name.replace(' Block', '')}
              </ToggleGroupItem>
            ))}
          </ToggleGroup>

          <div className="flex flex-col gap-3">
            {entries.map((entry) => (
              <LiftInputRow key={entry.exercise} entry={entry} onChange={update} />
            ))}
          </div>

          <Toggle
            variant="outline"
            pressed={withPullup}
            onPressedChange={setWithPullup}
            className="h-11 justify-start gap-2"
          >
            {withPullup && <Check />} Weighted pull-up
          </Toggle>

          <div className="flex flex-col gap-2">
            <Label htmlFor="title">Title (optional)</Label>
            <Input
              id="title"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Block 1"
              className="h-11"
            />
          </div>
        </CardContent>
      </Card>

      <Results program={program} hasInput={request !== null} />
    </div>
  )
}

function Results({ program, hasInput }: { program: ReturnType<typeof useProgram>; hasInput: boolean }) {
  if (!hasInput) {
    return <p className="py-12 text-center text-muted-foreground">Enter a 1RM to see your six weeks.</p>
  }
  if (program.isError) {
    return <p className="py-12 text-center text-destructive">{program.error.message}</p>
  }
  if (!program.data) {
    return <Loader2 aria-label="Calculating" className="mx-auto my-12 size-6 animate-spin text-muted-foreground" />
  }

  const copy = async () => {
    await navigator.clipboard.writeText(program.data.text)
    toast.success('Copied for Notes')
  }

  return (
    <section aria-label="Program" className="flex flex-col gap-4">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold">Your Block</h2>
        <Button variant="outline" className="h-11 gap-2" onClick={() => void copy()}>
          <ClipboardCopy /> Copy for Notes
        </Button>
      </div>
      <div className="grid gap-4 xl:grid-cols-2 2xl:grid-cols-3">
        {program.data.weeks.map((week) => (
          <WeekCard key={week.number} week={week} />
        ))}
      </div>
    </section>
  )
}

function selectedExercises(catalog: LiftCatalog | undefined, presetKey: string, withPullup: boolean): string[] {
  const preset = catalog?.presets.find((p) => p.key === presetKey)
  const lifts = preset ? [...preset.exercises] : []
  return withPullup ? [...lifts, WEIGHTED_PULLUP] : lifts
}

function emptyEntry(exercise: string): LiftEntry {
  return { exercise, oneRm: '', bodyWeight: '' }
}
