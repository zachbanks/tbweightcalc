import { Pencil, Plus, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { toast } from 'sonner'

import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { formatWeight } from '@/lib/lifts'
import { useOnline } from '@/lib/use-online'

import { type Bar, useBars, useDeleteBar, useSaveBar } from './queries'

/** Manage named bars (Axle Bar, Safety Squat Bar, ...). */
export function BarsScreen() {
  const bars = useBars()
  const remove = useDeleteBar()
  const online = useOnline()
  const [editing, setEditing] = useState<Bar | null>(null)

  return (
    <div className="mx-auto flex w-full max-w-2xl flex-col gap-4">
      <h1 className="text-2xl font-semibold tracking-tight">Bars</h1>
      <BarForm key={editing?.id ?? 'new'} bar={editing} onDone={() => setEditing(null)} />
      <ul className="flex flex-col gap-2" aria-label="Saved bars">
        {bars.data?.length === 0 && <li className="text-muted-foreground">No named bars yet.</li>}
        {bars.data?.map((bar) => (
          <li key={bar.id} className="flex items-center gap-2 rounded-xl border bg-card p-2 pl-4">
            <span className="flex-1 font-medium">{bar.name}</span>
            <span className="text-muted-foreground tabular-nums">{formatWeight(bar.weight)}</span>
            <Button
              variant="ghost"
              size="icon"
              className="size-11"
              aria-label={`Edit ${bar.name}`}
              disabled={!online}
              onClick={() => setEditing(bar)}
            >
              <Pencil />
            </Button>
            <Button
              variant="ghost"
              size="icon"
              className="size-11 text-destructive"
              aria-label={`Delete ${bar.name}`}
              disabled={!online}
              onClick={() => {
                remove.mutate(bar.id, {
                  onSuccess: () => toast.success(`Deleted ${bar.name}`),
                  onError: (error) => toast.error(error.message),
                })
              }}
            >
              <Trash2 />
            </Button>
          </li>
        ))}
      </ul>
    </div>
  )
}

function BarForm({ bar, onDone }: { bar: Bar | null; onDone: () => void }) {
  const save = useSaveBar()
  const online = useOnline()
  const [name, setName] = useState(bar?.name ?? '')
  const [weight, setWeight] = useState(bar ? String(bar.weight) : '')

  const submit = () => {
    save.mutate(
      { id: bar?.id, name, weight: Number(weight) },
      {
        onSuccess: (saved) => {
          toast.success(`Saved ${saved.name}`)
          setName('')
          setWeight('')
          onDone()
        },
        onError: (error) => toast.error(error.message),
      },
    )
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>{bar ? `Edit ${bar.name}` : 'Add a bar'}</CardTitle>
        <CardDescription>
          Named bars show in the lift heading, for example "DEADLIFT (Axle Bar - 25 lbs)".
        </CardDescription>
      </CardHeader>
      <CardContent>
        <form
          className="grid grid-cols-[1fr_6rem] items-end gap-2 sm:grid-cols-[1fr_6rem_auto]"
          onSubmit={(e) => {
            e.preventDefault()
            submit()
          }}
        >
          <div className="flex flex-col gap-1">
            <Label htmlFor="bar-name">Name</Label>
            <Input
              id="bar-name"
              className="h-11"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Axle Bar"
            />
          </div>
          <div className="flex flex-col gap-1">
            <Label htmlFor="bar-weight">Weight (lb)</Label>
            <Input
              id="bar-weight"
              className="h-11 tabular-nums"
              inputMode="decimal"
              value={weight}
              onChange={(e) => setWeight(e.target.value)}
              placeholder="25"
            />
          </div>
          <div className="col-span-2 flex gap-2 sm:col-span-1">
            <Button
              type="submit"
              className="h-11 flex-1 gap-2"
              disabled={save.isPending || !online || !name.trim() || !weight}
            >
              <Plus /> {bar ? 'Save' : 'Add'}
            </Button>
            {bar && (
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
