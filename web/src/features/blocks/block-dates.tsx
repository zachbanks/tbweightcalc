import { CalendarDays, Flag } from 'lucide-react'
import { useState } from 'react'
import { toast } from 'sonner'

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
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { canFinishBlock, today } from '@/lib/dates'
import { useOnline } from '@/lib/use-online'

import { type BlockOut, useSetBlockDates } from './queries'

/** Edit a Block's start date (blank means not started) and end date. */
export function EditDatesButton({ block }: { block: BlockOut }) {
  const [open, setOpen] = useState(false)
  const [start, setStart] = useState(block.start_date ?? '')
  const [end, setEnd] = useState(block.end_date ?? '')
  const setDates = useSetBlockDates()
  const online = useOnline()
  // ISO dates compare correctly as strings.
  const endBeforeStart = Boolean(start && end && end < start)

  const save = () => {
    setDates.mutate(
      { id: block.id, dates: { start_date: start || null, end_date: end || null } },
      {
        onSuccess: () => {
          setOpen(false)
          toast.success('Dates saved')
        },
        onError: (error) => toast.error(error.message),
      },
    )
  }

  return (
    <Dialog
      open={open}
      onOpenChange={(next) => {
        setOpen(next)
        setStart(block.start_date ?? '')
        setEnd(block.end_date ?? '')
      }}
    >
      <DialogTrigger asChild>
        <Button variant="outline" className="h-11 gap-2" disabled={!online}>
          <CalendarDays /> Edit Dates
        </Button>
      </DialogTrigger>
      <DialogContent>
        <form
          className="flex flex-col gap-4"
          onSubmit={(e) => {
            e.preventDefault()
            save()
          }}
        >
          <DialogHeader>
            <DialogTitle>Edit Dates</DialogTitle>
            <DialogDescription>Leave the start date blank for a Block you have not started.</DialogDescription>
          </DialogHeader>
          <DateField id="dates-start" label="Start Date" value={start} onChange={setStart} />
          <DateField id="dates-end" label="End Date" value={end} onChange={setEnd} />
          {endBeforeStart && <p className="text-sm text-destructive">The end date is before the start date</p>}
          <DialogFooter>
            <Button type="submit" className="h-11" disabled={endBeforeStart || setDates.isPending || !online}>
              Save
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}

function DateField(props: { id: string; label: string; value: string; onChange: (value: string) => void }) {
  return (
    <div className="flex flex-col gap-2">
      <Label htmlFor={props.id}>{props.label}</Label>
      <Input
        id={props.id}
        type="date"
        className="h-11"
        value={props.value}
        onChange={(e) => {
          props.onChange(e.target.value)
        }}
      />
    </div>
  )
}

/** "Finish Block": sets the end date to today. Hidden once finished or when the start date is after today. */
export function FinishBlockButton({ block }: { block: BlockOut }) {
  const setDates = useSetBlockDates()
  const online = useOnline()
  if (!canFinishBlock(block.start_date, block.end_date)) return null
  return (
    <Button
      variant="outline"
      className="h-11 gap-2"
      disabled={setDates.isPending || !online}
      onClick={() => {
        setDates.mutate(
          { id: block.id, dates: { start_date: block.start_date, end_date: today() } },
          {
            onSuccess: () => toast.success('Block finished'),
            onError: (error) => toast.error(error.message),
          },
        )
      }}
    >
      <Flag /> Finish Block
    </Button>
  )
}
