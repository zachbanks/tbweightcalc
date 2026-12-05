import { ArrowDown, ArrowUp, Pencil, Plus, X } from 'lucide-react'
import { useState } from 'react'
import { toast } from 'sonner'

import { ConfirmDeleteButton } from '@/components/confirm-delete-button'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import { useLiftCatalog } from '@/features/new-block/queries'
import { liftName } from '@/lib/lifts'
import { useOnline } from '@/lib/use-online'

import { addLift, liftsToAdd, MAX_PRESET_LIFTS, moveLift } from './preset-lifts'
import {
  type CustomLift,
  type CustomLiftIn,
  type CustomPreset,
  useCustomLifts,
  useCustomPresets,
  useDeleteCustomLift,
  useDeleteCustomPreset,
  useSaveCustomLift,
  useSaveCustomPreset,
} from './queries'

type Kind = CustomLiftIn['kind']

const KINDS: { value: Kind; label: string; hint: string }[] = [
  { value: 'barbell', label: 'Barbell', hint: 'Bar and plates, like bench press' },
  { value: 'bodyweight', label: 'Bodyweight', hint: 'Added weight over bodyweight, like the weighted pull-up' },
]

/** Your own lifts (name + Barbell or Bodyweight) and Lift presets, for New Block. */
export function CustomLiftsScreen() {
  const [editingLift, setEditingLift] = useState<CustomLift | null>(null)
  const [editingPreset, setEditingPreset] = useState<CustomPreset | null>(null)

  return (
    <div className="mx-auto flex w-full max-w-2xl flex-col gap-4">
      <h1 className="text-2xl font-semibold tracking-tight">Lifts &amp; presets</h1>
      <p className="text-sm text-muted-foreground">
        Your lifts use the Max Strength sets of their kind. Saved Blocks keep their lifts if you rename or delete one.
      </p>
      <LiftForm
        key={`lift-${String(editingLift?.id ?? 'new')}`}
        lift={editingLift}
        onDone={() => setEditingLift(null)}
      />
      <LiftList onEdit={setEditingLift} />
      <PresetForm
        key={`preset-${String(editingPreset?.id ?? 'new')}`}
        preset={editingPreset}
        onDone={() => setEditingPreset(null)}
      />
      <PresetList onEdit={setEditingPreset} />
    </div>
  )
}

function LiftList({ onEdit }: { onEdit: (lift: CustomLift) => void }) {
  const lifts = useCustomLifts()
  const remove = useDeleteCustomLift()
  const online = useOnline()

  return (
    <ul className="flex flex-col gap-2" aria-label="Your lifts">
      {lifts.isError && <li className="text-destructive">{lifts.error.message}</li>}
      {lifts.data?.length === 0 && <li className="text-muted-foreground">No lifts of your own yet.</li>}
      {lifts.data?.map((lift) => (
        <li key={lift.id} className="flex items-center gap-2 rounded-xl border bg-card p-2 pl-4">
          <span className="flex-1 font-medium">{lift.name}</span>
          <span className="text-sm text-muted-foreground">{lift.kind === 'barbell' ? 'Barbell' : 'Bodyweight'}</span>
          <Button
            variant="ghost"
            size="icon"
            className="size-11"
            aria-label={`Edit ${lift.name}`}
            disabled={!online}
            onClick={() => onEdit(lift)}
          >
            <Pencil />
          </Button>
          <ConfirmDeleteButton
            label={`Delete ${lift.name}`}
            title={`Delete ${lift.name}?`}
            description="Saved Blocks and 1RM history keep it. You can't use it in a new Block until you add it again."
            disabled={!online}
            onConfirm={() => {
              remove.mutate(lift.id, {
                onSuccess: () => toast.success(`Deleted ${lift.name}`),
                onError: (error) => toast.error(error.message),
              })
            }}
          />
        </li>
      ))}
    </ul>
  )
}

function LiftForm({ lift, onDone }: { lift: CustomLift | null; onDone: () => void }) {
  const save = useSaveCustomLift()
  const online = useOnline()
  const [name, setName] = useState(lift?.name ?? '')
  const [kind, setKind] = useState<Kind>(lift?.kind ?? 'barbell')

  const submit = () => {
    save.mutate(
      { id: lift?.id, name, kind },
      {
        onSuccess: (saved) => {
          toast.success(`Saved ${saved.name}`)
          setName('')
          setKind('barbell')
          onDone()
        },
        onError: (error) => toast.error(error.message),
      },
    )
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>{lift ? `Edit ${lift.name}` : 'Add a lift'}</CardTitle>
        <CardDescription>{KINDS.find((k) => k.value === kind)?.hint}</CardDescription>
      </CardHeader>
      <CardContent>
        <form
          className="flex flex-col gap-3"
          aria-label={lift ? `Edit ${lift.name}` : 'Add a lift'}
          onSubmit={(e) => {
            e.preventDefault()
            submit()
          }}
        >
          <div className="flex flex-col gap-1">
            <Label htmlFor="lift-name">Lift name</Label>
            <Input
              id="lift-name"
              className="h-11"
              maxLength={40}
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Pin Press"
            />
          </div>
          <ToggleGroup
            type="single"
            variant="outline"
            value={kind}
            onValueChange={(value) => {
              if (value) setKind(value as Kind)
            }}
            aria-label="Kind"
            className="grid w-full grid-cols-2"
          >
            {KINDS.map((k) => (
              <ToggleGroupItem key={k.value} value={k.value} className="h-11">
                {k.label}
              </ToggleGroupItem>
            ))}
          </ToggleGroup>
          <div className="flex gap-2">
            <Button type="submit" className="h-11 flex-1 gap-2" disabled={save.isPending || !online || !name.trim()}>
              <Plus /> {lift ? 'Save lift' : 'Add lift'}
            </Button>
            {lift && (
              <Button type="button" variant="outline" className="h-11" onClick={onDone}>
                Cancel
              </Button>
            )}
          </div>
        </form>
      </CardContent>
    </Card>
  )
}

function PresetList({ onEdit }: { onEdit: (preset: CustomPreset) => void }) {
  const presets = useCustomPresets()
  const remove = useDeleteCustomPreset()
  const online = useOnline()

  return (
    <ul className="flex flex-col gap-2" aria-label="Your presets">
      {presets.isError && <li className="text-destructive">{presets.error.message}</li>}
      {presets.data?.length === 0 && <li className="text-muted-foreground">No presets of your own yet.</li>}
      {presets.data?.map((preset) => (
        <li key={preset.id} className="flex items-center gap-2 rounded-xl border bg-card p-2 pl-4">
          <div className="flex min-w-0 flex-1 flex-col">
            <span className="font-medium">{preset.name}</span>
            <span className="truncate text-sm text-muted-foreground">{preset.exercises.map(liftName).join(', ')}</span>
          </div>
          <Button
            variant="ghost"
            size="icon"
            className="size-11"
            aria-label={`Edit ${preset.name}`}
            disabled={!online}
            onClick={() => onEdit(preset)}
          >
            <Pencil />
          </Button>
          <ConfirmDeleteButton
            label={`Delete ${preset.name}`}
            title={`Delete the ${preset.name} preset?`}
            description="Saved Blocks keep their lifts."
            disabled={!online}
            onConfirm={() => {
              remove.mutate(preset.id, {
                onSuccess: () => toast.success(`Deleted ${preset.name}`),
                onError: (error) => toast.error(error.message),
              })
            }}
          />
        </li>
      ))}
    </ul>
  )
}

function PresetForm({ preset, onDone }: { preset: CustomPreset | null; onDone: () => void }) {
  const save = useSaveCustomPreset()
  const catalog = useLiftCatalog()
  const online = useOnline()
  const [name, setName] = useState(preset?.name ?? '')
  const [lifts, setLifts] = useState<string[]>(preset?.exercises ?? [])
  const choices = liftsToAdd(catalog.data?.lifts.map((l) => l.exercise) ?? [], lifts)

  const submit = () => {
    save.mutate(
      { id: preset?.id, name, exercises: lifts },
      {
        onSuccess: (saved) => {
          toast.success(`Saved ${saved.name}`)
          setName('')
          setLifts([])
          onDone()
        },
        onError: (error) => toast.error(error.message),
      },
    )
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>{preset ? `Edit ${preset.name}` : 'Add a preset'}</CardTitle>
        <CardDescription>
          A preset picks up to {MAX_PRESET_LIFTS} lifts, in order. It shows next to Classic on New Block.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <form
          className="flex flex-col gap-3"
          aria-label={preset ? `Edit ${preset.name}` : 'Add a preset'}
          onSubmit={(e) => {
            e.preventDefault()
            submit()
          }}
        >
          <div className="flex flex-col gap-1">
            <Label htmlFor="preset-name">Preset name</Label>
            <Input
              id="preset-name"
              className="h-11"
              maxLength={40}
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Press Block"
            />
          </div>

          <ol className="flex flex-col gap-1" aria-label="Preset lifts">
            {lifts.map((exercise, index) => {
              const label = liftName(exercise)
              return (
                <li key={exercise} className="flex items-center gap-1 rounded-lg border pl-3">
                  <span className="flex-1 text-sm">
                    {index + 1}. {label}
                  </span>
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    className="size-11"
                    aria-label={`Move ${label} up`}
                    disabled={index === 0}
                    onClick={() => setLifts(moveLift(lifts, index, -1))}
                  >
                    <ArrowUp />
                  </Button>
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    className="size-11"
                    aria-label={`Move ${label} down`}
                    disabled={index === lifts.length - 1}
                    onClick={() => setLifts(moveLift(lifts, index, 1))}
                  >
                    <ArrowDown />
                  </Button>
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    className="size-11"
                    aria-label={`Remove ${label}`}
                    onClick={() => setLifts(lifts.filter((e) => e !== exercise))}
                  >
                    <X />
                  </Button>
                </li>
              )
            })}
          </ol>

          {choices.length > 0 && (
            <Select
              value=""
              onValueChange={(exercise) => {
                if (exercise) setLifts(addLift(lifts, exercise))
              }}
            >
              <SelectTrigger aria-label="Add a lift to the preset" className="h-11 w-full data-[size=default]:h-11">
                <SelectValue placeholder="Add a lift…" />
              </SelectTrigger>
              <SelectContent>
                {choices.map((exercise) => (
                  <SelectItem key={exercise} value={exercise} className="h-11">
                    {liftName(exercise)}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          )}

          <div className="flex gap-2">
            <Button
              type="submit"
              className="h-11 flex-1 gap-2"
              disabled={save.isPending || !online || !name.trim() || lifts.length === 0}
            >
              <Plus /> {preset ? 'Save preset' : 'Add preset'}
            </Button>
            {preset && (
              <Button type="button" variant="outline" className="h-11" onClick={onDone}>
                Cancel
              </Button>
            )}
          </div>
        </form>
      </CardContent>
    </Card>
  )
}
