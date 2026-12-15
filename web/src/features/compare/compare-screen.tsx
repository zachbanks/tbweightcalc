import { ArrowLeft } from 'lucide-react'
import { Link, useSearchParams } from 'react-router'

import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { type BlockSummary, useBlocks } from '@/features/blocks/queries'
import { signed } from '@/features/next-block/next-block'
import { formatBlockDates } from '@/lib/dates'
import { formatWeight, liftName } from '@/lib/lifts'
import { cn } from '@/lib/utils'

import { compareBlocks, defaultPair, type LiftChange } from './compare'

/** 1RM change per lift between two Blocks. */
export function CompareScreen() {
  const blocks = useBlocks()
  const [params, setParams] = useSearchParams()
  const list = blocks.data ?? []
  const pair = defaultPair(list, idParam(params.get('from')), idParam(params.get('to')))
  const from = list.find((b) => b.id === pair.from)
  const to = list.find((b) => b.id === pair.to)

  const pick = (key: 'from' | 'to', id: string) => {
    const next = { from: String(pair.from ?? ''), to: String(pair.to ?? ''), [key]: id }
    setParams(next, { replace: true })
  }

  return (
    <div className="mx-auto flex w-full max-w-2xl flex-col gap-4">
      <Button asChild variant="ghost" className="h-11 w-fit gap-2 px-2">
        <Link to="/blocks">
          <ArrowLeft /> Blocks
        </Link>
      </Button>
      <h1 className="text-2xl font-semibold tracking-tight">Compare Blocks</h1>
      {blocks.isError && <p className="text-destructive">{blocks.error.message}</p>}

      <div className="grid gap-3 sm:grid-cols-2">
        <BlockPicker label="From" blocks={list} value={pair.from} onChange={(id) => pick('from', id)} />
        <BlockPicker label="To" blocks={list} value={pair.to} onChange={(id) => pick('to', id)} />
      </div>

      {from && to ? (
        <ul className="flex flex-col gap-2" aria-label="1RM changes">
          {compareBlocks(from, to).map((row) => (
            <ChangeRow key={row.exercise} row={row} />
          ))}
        </ul>
      ) : (
        blocks.data && <Card className="p-6 text-center text-muted-foreground">Save two Blocks to compare them.</Card>
      )}
    </div>
  )
}

interface PickerProps {
  label: string
  blocks: BlockSummary[]
  value: number | null
  onChange: (id: string) => void
}

function BlockPicker({ label, blocks, value, onChange }: PickerProps) {
  const id = `compare-${label.toLowerCase()}`
  return (
    <div className="flex min-w-0 flex-col gap-1">
      <Label htmlFor={id}>{label}</Label>
      <Select value={value === null ? '' : String(value)} onValueChange={onChange}>
        <SelectTrigger id={id} aria-label={label} className="h-11 w-full data-[size=default]:h-11">
          <SelectValue placeholder="Pick a Block" />
        </SelectTrigger>
        <SelectContent>
          {blocks.map((block) => (
            <SelectItem key={block.id} value={String(block.id)} className="h-11">
              {block.title} · {formatBlockDates(block.start_date, block.end_date)}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
    </div>
  )
}

function ChangeRow({ row }: { row: LiftChange }) {
  const tone =
    row.changeLb === null || row.changeLb === 0
      ? 'text-muted-foreground'
      : row.changeLb > 0
        ? 'text-emerald-700 dark:text-emerald-400'
        : 'text-destructive'
  return (
    <li className="flex items-center justify-between gap-3 rounded-xl border bg-card p-4">
      <div className="min-w-0">
        <p className="truncate font-semibold">{liftName(row.exercise)}</p>
        <p className="text-sm text-muted-foreground tabular-nums">
          {row.from === null || row.to === null
            ? row.from === null
              ? `Only in To: ${formatWeight(row.to ?? 0)}`
              : `Only in From: ${formatWeight(row.from)}`
            : `${formatWeight(row.from)} → ${formatWeight(row.to)}`}
        </p>
      </div>
      {row.changeLb !== null && row.changePercent !== null && (
        <div className={cn('shrink-0 text-right font-semibold tabular-nums', tone)}>
          <p>{signed(row.changeLb)} lb</p>
          <p className="text-sm">{signed(row.changePercent)}%</p>
        </div>
      )}
    </li>
  )
}

function idParam(text: string | null): number | null {
  const value = Number(text)
  return text && Number.isInteger(value) ? value : null
}
