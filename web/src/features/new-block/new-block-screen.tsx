import { useMemo, useState } from 'react'

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Checkbox } from '@/components/ui/checkbox'
import { Label } from '@/components/ui/label'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import { liftName } from '@/lib/lifts'

import { type BlockDraft, EMPTY_DRAFT } from './draft'
import { useBars } from '@/features/bars/queries'
import { bodyweightDefaults, latestBodyweight } from '@/features/bodyweight/latest'
import { useBodyweight } from '@/features/bodyweight/queries'
import { loadedDraft } from '@/features/next-block/next-block'
import { OutputActions } from '@/features/output/output-actions'

import { BlockNameField } from './block-name-field'
import { LiftInputRow } from './lift-input-row'
import { LoadBlockPicker } from './load-block-picker'
import { ProgramResults } from './program-results'
import { CUSTOM, matchingPreset } from './presets'
import { CalculateError, useLiftCatalog, useProgram } from './queries'
import {
  bodyweightLifts,
  buildCalculateRequest,
  type CalculateRequest,
  type LiftEntry,
  liftErrors,
  STANDARD_BAR,
  WEIGHTED_PULLUP,
  type WeekChoice,
} from './request'

const WEEKS: WeekChoice[] = ['all', 1, 2, 3, 4, 5, 6]

interface Props {
  initial?: BlockDraft
  /** Rendered next to Copy for Notes once a program is shown (e.g. Save). */
  actions?: (state: { request: CalculateRequest; draft: BlockDraft }) => React.ReactNode
  /** Defaults for new lift rows (e.g. latest bodyweight). */
  defaults?: Partial<LiftEntry>
}

export function NewBlockScreen({ initial = EMPTY_DRAFT, actions, defaults }: Props) {
  const catalog = useLiftCatalog()
  const bars = useBars()
  const bodyweight = useBodyweight()
  const rowDefaults = useMemo(
    () => ({ ...bodyweightDefaults(bodyweight.data), ...defaults }),
    [bodyweight.data, defaults],
  )
  const [draft, setDraft] = useState(initial)
  const patch = (p: Partial<BlockDraft>) => {
    setDraft((d) => ({ ...d, ...p }))
  }

  const entries = useMemo(
    () => draft.exercises.map((e) => draft.values[e] ?? emptyEntry(e, rowDefaults)),
    [draft.exercises, draft.values, rowDefaults],
  )
  const overBodyweight = useMemo(() => bodyweightLifts(catalog.data?.lifts), [catalog.data])
  const request = useMemo(
    () =>
      buildCalculateRequest(entries, {
        title: draft.customName ? draft.title : '',
        week: draft.week,
        bodyweight: overBodyweight,
      }),
    [entries, draft.title, draft.customName, draft.week, overBodyweight],
  )
  const program = useProgram(request)
  const issues = program.error instanceof CalculateError ? program.error.issues : []
  const errors = liftErrors(program.request, issues)
  const resolved = Object.fromEntries((program.data?.weeks[0]?.lifts ?? []).map((l) => [l.exercise, l.one_rm]))

  const update = (entry: LiftEntry) => {
    patch({ values: { ...draft.values, [entry.exercise]: entry } })
  }
  const pickPreset = (key: string) => {
    const preset = catalog.data?.presets.find((p) => p.key === key)
    const keepPullup = draft.exercises.includes(WEIGHTED_PULLUP)
    const lifts = preset ? [...preset.exercises] : draft.exercises.filter((e) => e !== WEIGHTED_PULLUP)
    const addPullup = keepPullup && !lifts.includes(WEIGHTED_PULLUP)
    patch({ presetKey: key, exercises: addPullup ? [...lifts, WEIGHTED_PULLUP] : lifts })
  }
  const toggleLift = (exercise: string, on: boolean) => {
    const sorted = toggledLifts(draft.exercises, exercise, on, catalog.data?.lifts.map((l) => l.exercise) ?? [])
    patch({ exercises: sorted, presetKey: matchingPreset(catalog.data?.presets ?? [], sorted) })
  }

  const showProgram = request !== null && program.request !== null
  const generalError = issues.length > 0 && Object.keys(errors).length > 0 ? null : (program.error?.message ?? null)

  return (
    <div className="mx-auto grid w-full max-w-6xl gap-6 lg:grid-cols-[24rem_1fr] lg:items-start">
      {/* Phone: a flat form (no card around the lift cards); desktop: a sticky panel. */}
      <Card className="max-lg:gap-4 max-lg:overflow-visible max-lg:rounded-none max-lg:bg-transparent max-lg:py-0 max-lg:ring-0 lg:sticky lg:top-6">
        <CardHeader className="max-lg:px-0">
          <CardTitle className="text-2xl font-bold">New Block</CardTitle>
          <CardDescription>Enter a 1RM, weight x reps (225x5), or 300 + 5%.</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-5 max-lg:px-0">
          <LoadBlockPicker
            onLoad={(block) => {
              const presets = catalog.data?.presets ?? []
              setDraft(loadedDraft(block, presets, overBodyweight, latestBodyweight(bodyweight.data)?.weight))
            }}
          />

          <ToggleGroup
            type="single"
            variant="outline"
            value={draft.presetKey}
            onValueChange={(key) => {
              if (key) pickPreset(key)
            }}
            aria-label="Lift preset"
            className="grid w-full grid-cols-4"
          >
            {catalog.data?.presets.map((preset) => (
              <ToggleGroupItem key={preset.key} value={preset.key} className="h-11 px-1 text-xs sm:text-sm">
                {preset.name.replace(' Block', '')}
              </ToggleGroupItem>
            ))}
            <ToggleGroupItem value={CUSTOM} className="h-11 px-1 text-xs sm:text-sm">
              Custom
            </ToggleGroupItem>
          </ToggleGroup>

          {draft.presetKey === CUSTOM && (
            <fieldset className="grid grid-cols-2 gap-1" aria-label="Lifts">
              {catalog.data?.lifts.map(({ exercise }) => (
                <label key={exercise} className="flex h-11 items-center gap-2 rounded-md px-2 text-sm hover:bg-accent">
                  <Checkbox
                    checked={draft.exercises.includes(exercise)}
                    onCheckedChange={(on) => {
                      toggleLift(exercise, on === true)
                    }}
                  />
                  {liftName(exercise)}
                </label>
              ))}
            </fieldset>
          )}

          <div className="flex flex-col gap-3">
            {entries.map((entry) => (
              <LiftInputRow
                key={entry.exercise}
                entry={entry}
                resolved={resolved[entry.exercise]}
                error={errors[entry.exercise]}
                onChange={update}
                bars={bars.data ?? []}
                latestBodyweight={latestBodyweight(bodyweight.data)}
                bodyweight={overBodyweight.has(entry.exercise)}
              />
            ))}
          </div>

          {draft.presetKey !== CUSTOM && (
            <label className="flex h-11 items-center gap-2 text-sm">
              <Checkbox
                checked={draft.exercises.includes(WEIGHTED_PULLUP)}
                onCheckedChange={(on) => {
                  toggleLift(WEIGHTED_PULLUP, on === true)
                }}
              />
              Weighted pull-up
            </label>
          )}

          <div className="flex flex-col gap-2">
            <Label id="weeks-label">Weeks</Label>
            <ToggleGroup
              type="single"
              variant="outline"
              value={String(draft.week)}
              onValueChange={(v) => {
                if (v) patch({ week: v === 'all' ? 'all' : (Number(v) as WeekChoice) })
              }}
              aria-labelledby="weeks-label"
              className="grid w-full grid-cols-7"
            >
              {WEEKS.map((w) => (
                <ToggleGroupItem
                  key={w}
                  value={String(w)}
                  aria-label={w === 'all' ? 'All weeks' : `Week ${String(w)}`}
                  className="h-11 px-0"
                >
                  {w === 'all' ? 'All' : w}
                </ToggleGroupItem>
              ))}
            </ToggleGroup>
          </div>

          <BlockNameField title={draft.title} customName={draft.customName} onChange={patch} />
        </CardContent>
      </Card>

      <ProgramResults
        program={showProgram ? program.data : undefined}
        pending={program.isFetching}
        hasInput={request !== null}
        error={generalError}
        actions={
          request &&
          program.request &&
          program.data && (
            <>
              {actions?.({ request, draft })}
              <OutputActions
                source={{ kind: 'calculate', request: program.request }}
                text={program.data.text}
                markdown={program.data.markdown}
              />
            </>
          )
        }
      />
    </div>
  )
}

/** The lifts with ``exercise`` added or removed, in catalog order (built-in lifts first, then yours). */
function toggledLifts(current: string[], exercise: string, on: boolean, order: string[]): string[] {
  const next = on ? [...current, exercise] : current.filter((e) => e !== exercise)
  return order.filter((e) => next.includes(e))
}

function emptyEntry(exercise: string, defaults: Partial<LiftEntry> = {}): LiftEntry {
  return { exercise, oneRm: '', reps: '', bodyWeight: '', barWeight: String(STANDARD_BAR), barLabel: '', ...defaults }
}
