import { Save } from 'lucide-react'
import { useState } from 'react'
import { useNavigate } from 'react-router'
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
import type { CalculateRequest } from '@/features/new-block/request'
import { today } from '@/lib/dates'
import { useOnline } from '@/lib/use-online'

import { useCreateBlock, useNextTitle } from './queries'

/** Save the current program as a Block, asking for the start date. The name comes from the form. */
export function SaveBlockButton({ request }: { request: CalculateRequest }) {
  const [open, setOpen] = useState(false)
  const [startDate, setStartDate] = useState(today())
  const create = useCreateBlock()
  const generated = useNextTitle(startDate)
  const online = useOnline()
  const navigate = useNavigate()
  const custom = request.title?.trim() ?? ''

  const save = () => {
    create.mutate(
      { ...request, title: custom || null, start_date: startDate || null },
      {
        onSuccess: (block) => {
          setOpen(false)
          toast.success(`Saved ${block.title}`)
          void navigate(`/blocks/${String(block.id)}`)
        },
        onError: (error) => toast.error(error.message),
      },
    )
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button className="h-11 gap-2" disabled={!online}>
          <Save /> Save Block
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
            <DialogTitle>Save Block</DialogTitle>
            <DialogDescription>Saved Blocks keep the program exactly as shown.</DialogDescription>
          </DialogHeader>
          <p className="text-sm">
            <span className="text-muted-foreground">Name: </span>
            <span className="font-semibold">{custom || generated.data}</span>
          </p>
          <div className="flex flex-col gap-2">
            <Label htmlFor="save-start">Start date</Label>
            <Input
              id="save-start"
              type="date"
              className="h-11"
              value={startDate}
              onChange={(e) => {
                setStartDate(e.target.value)
              }}
            />
          </div>
          <DialogFooter>
            <Button type="submit" className="h-11" disabled={create.isPending || !online}>
              Save
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
