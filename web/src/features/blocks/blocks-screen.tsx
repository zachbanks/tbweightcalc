import { ChevronRight, GitCompare, LayoutList, Plus } from 'lucide-react'
import { Link } from 'react-router'

import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { formatBlockDates } from '@/lib/dates'
import { formatWeight, liftName } from '@/lib/lifts'

import { useBlocks } from './queries'

export function BlocksScreen() {
  const blocks = useBlocks()

  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-4">
      <div className="flex items-center justify-between gap-2">
        <h1 className="text-2xl font-semibold tracking-tight">Blocks</h1>
        <div className="flex gap-2">
          {(blocks.data?.length ?? 0) >= 2 && (
            <Button asChild variant="outline" className="h-11 gap-2">
              <Link to="/blocks/compare">
                <GitCompare /> Compare
              </Link>
            </Button>
          )}
          <Button asChild className="h-11 gap-2">
            <Link to="/new">
              <Plus /> New Block
            </Link>
          </Button>
        </div>
      </div>
      {blocks.isError && <p className="text-destructive">{blocks.error.message}</p>}
      {blocks.data?.length === 0 && (
        <Card className="flex flex-col items-center gap-3 p-10 text-center">
          <LayoutList className="size-8 text-muted-foreground" />
          <p className="text-muted-foreground">No saved Blocks yet.</p>
          <Button asChild className="h-11">
            <Link to="/new">Start a New Block</Link>
          </Button>
        </Card>
      )}
      <ul className="flex flex-col gap-3">
        {blocks.data?.map((block) => (
          <li key={block.id}>
            <Link
              to={`/blocks/${String(block.id)}`}
              className="flex items-center gap-3 rounded-xl border bg-card p-4 transition-colors hover:bg-accent"
            >
              <div className="flex min-w-0 flex-1 flex-col gap-2">
                <div className="flex items-baseline justify-between gap-2">
                  <span className="flex min-w-0 items-center gap-2">
                    <span className="truncate font-semibold">{block.title}</span>
                    {block.is_current && <Badge className="shrink-0">Current</Badge>}
                  </span>
                  <span className="shrink-0 text-sm text-muted-foreground">
                    {formatBlockDates(block.start_date, block.end_date)}
                  </span>
                </div>
                <div className="flex flex-wrap gap-1">
                  {block.lifts.map((lift) => (
                    <Badge key={lift.exercise} variant="secondary" className="font-normal">
                      {liftName(lift.exercise)} {formatWeight(lift.one_rm)}
                      {lift.bars && lift.bars.length > 0 && ` · ${lift.bars.join(' / ')}`}
                    </Badge>
                  ))}
                </div>
              </div>
              <ChevronRight className="size-5 shrink-0 text-muted-foreground" />
            </Link>
          </li>
        ))}
      </ul>
    </div>
  )
}
