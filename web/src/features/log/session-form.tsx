import { useQueryClient } from '@tanstack/react-query'
import { Check } from 'lucide-react'
import { useState } from 'react'
import { useNavigate } from 'react-router'
import { toast } from 'sonner'

import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { Checkbox } from '@/components/ui/checkbox'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Textarea } from '@/components/ui/textarea'
import { type BlockOut, blockQuery, useBlocks } from '@/features/blocks/queries'
import { useBodyweight } from '@/features/bodyweight/queries'
import { liftName } from '@/lib/lifts'

import { useSaveSession } from './queries'
import { buildSnapshot, type LiftLog, liftMet, type SessionDraft } from './sessions'

const optionalInt = (value: string) => (value.trim() === '' ? null : Number(value))

/** The Strength Session form, shared by Log Past Session and editing a saved Session. */
export function SessionForm({ id, initial }: { id: string; initial: SessionDraft }) {
  const [draft, setDraft] = useState(initial)
  const save = useSaveSession()
  const navigate = useNavigate()
  const latestBodyweight = useBodyweight().data?.[0]?.weight ?? null
  const update = (patch: Partial<SessionDraft>) => {
    setDraft((current) => ({ ...current, ...patch }))
  }
  const setLift = (index: number, patch: Partial<LiftLog>) => {
    setDraft((current) => ({
      ...current,
      snapshot: { lifts: current.snapshot.lifts.map((lift, i) => (i === index ? { ...lift, ...patch } : lift)) },
    }))
  }
  const pickWeek = (block: BlockOut | null, number: number | null) => {
    const week = block?.program.weeks.find((w) => w.number === number)
    update({
      block,
      week: week?.number ?? null,
      snapshot: week ? buildSnapshot(week, latestBodyweight) : { lifts: [] },
    })
  }

  const submit = () => {
    save.mutate(
      {
        id,
        body: {
          kind: 'strength',
          started_at: `${draft.date}T${draft.time}:00`,
          duration_minutes: optionalInt(draft.duration),
          effort: optionalInt(draft.effort),
          notes: draft.notes,
          block_id: draft.block?.id ?? null,
          week: draft.week,
          snapshot: draft.snapshot,
          updated_at: new Date().toISOString(),
        },
      },
      {
        onSuccess: () => {
          toast.success('Session saved')
          void navigate('/log')
        },
        onError: (error) => toast.error(error.message),
      },
    )
  }

  return (
    <form
      className="flex flex-col gap-4"
      onSubmit={(e) => {
        e.preventDefault()
        submit()
      }}
    >
      <PlanPickers draft={draft} onPick={pickWeek} />
      <div className="grid grid-cols-2 gap-3">
        <Field id="session-date" label="Date">
          <Input
            id="session-date"
            type="date"
            required
            className="h-11"
            value={draft.date}
            onChange={(e) => update({ date: e.target.value })}
          />
        </Field>
        <Field id="session-time" label="Start Time">
          <Input
            id="session-time"
            type="time"
            required
            className="h-11"
            value={draft.time}
            onChange={(e) => update({ time: e.target.value })}
          />
        </Field>
        <Field id="session-duration" label="Duration (min)">
          <Input
            id="session-duration"
            type="number"
            inputMode="numeric"
            min={0}
            max={1440}
            className="h-11"
            value={draft.duration}
            onChange={(e) => update({ duration: e.target.value })}
          />
        </Field>
        <Field id="session-effort" label="Effort (1–10)">
          <Input
            id="session-effort"
            type="number"
            inputMode="numeric"
            min={1}
            max={10}
            className="h-11"
            value={draft.effort}
            onChange={(e) => update({ effort: e.target.value })}
          />
        </Field>
      </div>
      {draft.snapshot.lifts.map((lift, index) => (
        <LiftLogCard key={lift.exercise} lift={lift} onChange={(patch) => setLift(index, patch)} />
      ))}
      <Field id="session-notes" label="Notes">
        <Textarea
          id="session-notes"
          maxLength={2000}
          value={draft.notes}
          onChange={(e) => update({ notes: e.target.value })}
        />
      </Field>
      <Button type="submit" className="h-11" disabled={save.isPending || draft.snapshot.lifts.length === 0}>
        Save Session
      </Button>
    </form>
  )
}

function Field({ id, label, children }: { id: string; label: string; children: React.ReactNode }) {
  return (
    <div className="flex flex-col gap-1.5">
      <Label htmlFor={id}>{label}</Label>
      {children}
    </div>
  )
}

/** Block and Week pickers. Picking either rebuilds the planned Lifts. */
function PlanPickers({
  draft,
  onPick,
}: {
  draft: SessionDraft
  onPick: (block: BlockOut | null, week: number | null) => void
}) {
  const blocks = useBlocks()
  const queryClient = useQueryClient()
  const pickBlock = async (id: string) => {
    try {
      const block = await queryClient.query(blockQuery(Number(id)))
      onPick(block, block?.current_week ?? block?.program.weeks[0]?.number ?? null)
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Could not load the Block')
    }
  }
  return (
    <div className="grid grid-cols-[2fr_1fr] gap-3">
      <Field id="session-block" label="Block">
        <Select value={draft.block ? String(draft.block.id) : ''} onValueChange={(id) => void pickBlock(id)}>
          <SelectTrigger id="session-block" aria-label="Block" className="h-11 w-full data-[size=default]:h-11">
            <SelectValue placeholder="No Block" />
          </SelectTrigger>
          <SelectContent>
            {blocks.data?.map((block) => (
              <SelectItem key={block.id} value={String(block.id)}>
                {block.title}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </Field>
      <Field id="session-week" label="Week">
        <Select
          value={draft.week ? String(draft.week) : ''}
          disabled={!draft.block}
          onValueChange={(week) => onPick(draft.block, Number(week))}
        >
          <SelectTrigger id="session-week" aria-label="Week" className="h-11 w-full data-[size=default]:h-11">
            <SelectValue placeholder={draft.week ? `Week ${String(draft.week)}` : 'Week'} />
          </SelectTrigger>
          <SelectContent>
            {draft.block?.program.weeks.map((w) => (
              <SelectItem key={w.number} value={String(w.number)}>
                Week {w.number}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </Field>
    </div>
  )
}

/** One Lift: a checkbox per Working set up to the top of the range, the minimum marked. */
function LiftLogCard({ lift, onChange }: { lift: LiftLog; onChange: (patch: Partial<LiftLog>) => void }) {
  const name = liftName(lift.exercise)
  const done = lift.sets_done
  const slug = lift.exercise.replace(/\s+/g, '-')
  return (
    <Card data-testid={`lift-${slug}`} className="flex flex-col gap-3 p-4">
      <div className="flex items-baseline justify-between gap-3">
        <h2 className="font-semibold">{name}</h2>
        <span className="text-sm text-muted-foreground tabular-nums">
          {lift.set_rep} @ {lift.weight} lb
        </span>
      </div>
      <fieldset className="flex flex-wrap items-center gap-2" disabled={lift.skipped ?? false}>
        <legend className="sr-only">{name} Working sets</legend>
        {Array.from({ length: lift.sets_max }, (_, i) => i + 1).map((n) => (
          <label
            key={n}
            className="flex size-11 flex-col items-center justify-center gap-0.5 rounded-lg border text-xs"
          >
            <Checkbox
              aria-label={`${name} set ${String(n)}`}
              checked={n <= done}
              onCheckedChange={(checked) => onChange({ sets_done: checked ? n : n - 1 })}
            />
            <span className={n === lift.sets_min ? 'font-semibold' : 'text-muted-foreground'}>
              {n === lift.sets_min ? 'min' : n}
            </span>
          </label>
        ))}
        {liftMet(lift) && !lift.skipped && (
          <Badge variant="secondary" className="gap-1">
            <Check className="size-3" /> Met
          </Badge>
        )}
      </fieldset>
      <div className="grid grid-cols-2 gap-3">
        <Field id={`${slug}-weight`} label="Changed Weight">
          <Input
            id={`${slug}-weight`}
            type="number"
            inputMode="decimal"
            min={0}
            className="h-11"
            placeholder="Same"
            value={lift.changed_weight ?? ''}
            onChange={(e) => onChange({ changed_weight: e.target.value === '' ? null : Number(e.target.value) })}
          />
        </Field>
        <Field id={`${slug}-bar`} label="Bar">
          <Input
            id={`${slug}-bar`}
            className="h-11"
            maxLength={60}
            placeholder="Standard"
            value={lift.bar ?? ''}
            onChange={(e) => onChange({ bar: e.target.value || null })}
          />
        </Field>
        {lift.bodyweight != null && (
          <Field id={`${slug}-bodyweight`} label="Bodyweight">
            <Input
              id={`${slug}-bodyweight`}
              aria-label={`${name} bodyweight`}
              type="number"
              inputMode="decimal"
              className="h-11"
              value={lift.bodyweight}
              onChange={(e) => onChange({ bodyweight: Number(e.target.value) || null })}
            />
          </Field>
        )}
      </div>
      <label className="flex min-h-11 items-center gap-2 text-sm">
        <Checkbox
          aria-label={`Skip ${name}`}
          checked={lift.skipped ?? false}
          onCheckedChange={(checked) => onChange({ skipped: checked === true })}
        />
        Skipped
      </label>
      <Input
        aria-label={`${name} notes`}
        className="h-11"
        maxLength={1000}
        placeholder="Notes"
        value={lift.notes ?? ''}
        onChange={(e) => onChange({ notes: e.target.value })}
      />
    </Card>
  )
}
