import { ArrowRight, CopyPlus } from 'lucide-react'
import { useState } from 'react'
import { useNavigate } from 'react-router'

import { SignedInput } from '@/components/signed-input'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog'
import { Label } from '@/components/ui/label'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import type { BlockOut } from '@/features/blocks/queries'
import { formatWeight, liftName } from '@/lib/lifts'

import { adjustOneRm, PERCENT_PRESETS, type PercentChanges, percentsToSearch, signed } from './next-block'

/** Pick the change to each 1RM, then open the next Block for review. */
export function NextBlockButton({ block }: { block: BlockOut }) {
  const navigate = useNavigate()
  const [allText, setAllText] = useState('')
  const [liftText, setLiftText] = useState<Record<string, string>>({})

  const all = toNumber(allText) ?? 0
  const changes: PercentChanges = { all, lifts: {} }
  for (const [exercise, text] of Object.entries(liftText)) {
    const value = toNumber(text)
    if (value !== null) changes.lifts[exercise] = value
  }
  const preset = PERCENT_PRESETS.find((p) => toNumber(allText) === p)

  return (
    <Dialog>
      <DialogTrigger asChild>
        <Button variant="outline" className="h-11 gap-2">
          <CopyPlus /> Next block
        </Button>
      </DialogTrigger>
      <DialogContent className="max-h-[90dvh] overflow-y-auto">
        <form
          className="flex flex-col gap-4"
          onSubmit={(e) => {
            e.preventDefault()
            void navigate(`/blocks/${String(block.id)}/next?${percentsToSearch(changes).toString()}`)
          }}
        >
          <DialogHeader>
            <DialogTitle>Next block</DialogTitle>
            <DialogDescription>Copy this Block with new 1RMs. You review it before you save.</DialogDescription>
          </DialogHeader>

          <div className="flex flex-col gap-2">
            <Label id="next-all-label">All lifts</Label>
            <ToggleGroup
              type="single"
              variant="outline"
              value={preset === undefined ? '' : String(preset)}
              onValueChange={(v) => {
                if (v) setAllText(v)
              }}
              aria-labelledby="next-all-label"
              className="grid w-full grid-cols-3"
            >
              {PERCENT_PRESETS.map((p) => (
                <ToggleGroupItem key={p} value={String(p)} className="h-11 tabular-nums">
                  {signed(p)}%
                </ToggleGroupItem>
              ))}
            </ToggleGroup>
            <Label htmlFor="next-all" className="text-xs text-muted-foreground">
              Or type a change (%)
            </Label>
            <SignedInput
              id="next-all"
              name="All lifts change"
              aria-label="All lifts change (%)"
              placeholder="0"
              value={allText}
              onChange={setAllText}
            />
          </div>

          <fieldset className="flex flex-col gap-2">
            <legend className="mb-1 text-sm font-medium">Per lift (optional)</legend>
            {block.lifts.map((lift) => {
              const name = liftName(lift.exercise)
              const percent = changes.lifts[lift.exercise] ?? all
              return (
                <div key={lift.exercise} className="grid grid-cols-[1fr_9rem] items-center gap-2">
                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium">{name}</p>
                    <p className="text-xs text-muted-foreground tabular-nums">
                      {`${formatWeight(lift.one_rm)} → ${formatWeight(adjustOneRm(lift.one_rm, percent))}`}
                    </p>
                  </div>
                  <SignedInput
                    id={`next-${lift.exercise.replace(/\s+/g, '-')}`}
                    name={`${name} change`}
                    aria-label={`${name} change (%)`}
                    placeholder={signed(all)}
                    value={liftText[lift.exercise] ?? ''}
                    onChange={(text) => setLiftText((t) => ({ ...t, [lift.exercise]: text }))}
                  />
                </div>
              )
            })}
          </fieldset>

          <DialogFooter>
            <Button type="submit" className="h-11 gap-2">
              Review <ArrowRight />
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}

function toNumber(text: string): number | null {
  const trimmed = text.trim()
  if (trimmed === '' || trimmed === '-') return null
  const value = Number(trimmed)
  return Number.isFinite(value) ? value : null
}
