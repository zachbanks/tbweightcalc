import { ArrowLeft, GitCompare, Trash2 } from 'lucide-react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router'
import { toast } from 'sonner'

import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from '@/components/ui/alert-dialog'
import { Button } from '@/components/ui/button'
import { ProgramResults } from '@/features/new-block/program-results'
import { MakeCurrentButton } from '@/features/current/make-current-button'
import { NextBlockButton } from '@/features/next-block/next-block-button'
import { OutputActions } from '@/features/output/output-actions'
import { formatBlockDates } from '@/lib/dates'
import { useOnline } from '@/lib/use-online'

import { EditDatesButton } from './block-dates'
import { type BlockOut, useBlock, useDeleteBlock } from './queries'
import { RegenerateBlockButton } from './regenerate-block-button'
import { shownWeeks, type WeekFilter, weekFromSearch } from './week-filter'
import { WeekFilterBar } from './week-filter-bar'

export function BlockDetailScreen() {
  const id = Number(useParams().blockId)
  const block = useBlock(id)
  const [search, setSearch] = useSearchParams()
  const weeks = block.data?.program.weeks.map((w) => w.number) ?? []
  const filter = weekFromSearch(search.get('week'), weeks)
  const setFilter = (next: WeekFilter) => {
    setSearch(next === 'all' ? {} : { week: String(next) }, { replace: true })
  }
  const program = block.data
    ? { ...block.data.program, weeks: shownWeeks(block.data.program.weeks, filter) }
    : undefined

  if (block.data === null) {
    return (
      <div className="mx-auto flex max-w-3xl flex-col items-center gap-4 py-12">
        <p className="text-muted-foreground">That Block no longer exists.</p>
        <Button asChild variant="outline" className="h-11">
          <Link to="/blocks">Back to Blocks</Link>
        </Button>
      </div>
    )
  }

  return (
    <div className="mx-auto flex w-full max-w-6xl flex-col gap-4">
      <Button asChild variant="ghost" className="h-11 w-fit gap-2 px-2">
        <Link to="/blocks">
          <ArrowLeft /> Blocks
        </Link>
      </Button>
      {block.data && <BlockHeader block={block.data} />}
      {weeks.length > 1 && <WeekFilterBar weeks={weeks} value={filter} onChange={setFilter} />}
      <ProgramResults
        program={program}
        pending={block.isFetching}
        hasInput
        error={block.error?.message ?? null}
        heading="Program"
        actions={
          block.data && (
            <OutputActions
              source={{ kind: 'block', id: block.data.id, title: block.data.title }}
              text={block.data.program.text}
              markdown={block.data.program.markdown}
            />
          )
        }
      />
    </div>
  )
}

function BlockHeader({ block }: { block: BlockOut }) {
  return (
    <header className="flex flex-col gap-3 sm:flex-row sm:flex-wrap sm:items-start sm:justify-between">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight">{block.title}</h1>
        <p className="label-caps text-muted-foreground">{formatBlockDates(block.start_date, block.end_date)}</p>
      </div>
      <div className="grid grid-cols-2 gap-2 *:w-full [&>*:last-child:nth-child(odd)]:col-span-2 sm:flex sm:flex-wrap sm:*:w-auto">
        <MakeCurrentButton block={block} />
        <EditDatesButton block={block} />
        <RegenerateBlockButton block={block} />
        <NextBlockButton block={block} />
        <Button asChild variant="outline" className="h-11 gap-2">
          <Link to={`/blocks/compare?to=${String(block.id)}`}>
            <GitCompare /> Compare
          </Link>
        </Button>
        <DeleteBlockButton block={block} />
      </div>
    </header>
  )
}

function DeleteBlockButton({ block }: { block: BlockOut }) {
  const remove = useDeleteBlock()
  const navigate = useNavigate()
  const online = useOnline()

  return (
    <AlertDialog>
      <AlertDialogTrigger asChild>
        <Button variant="outline" className="h-11 gap-2 text-destructive" disabled={!online}>
          <Trash2 /> Delete
        </Button>
      </AlertDialogTrigger>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>Delete {block.title}?</AlertDialogTitle>
          <AlertDialogDescription>This removes the Block and its program. You can't undo it.</AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel className="h-11">Cancel</AlertDialogCancel>
          <AlertDialogAction
            className="h-11"
            onClick={() => {
              remove.mutate(block.id, {
                onSuccess: () => {
                  toast.success(`Deleted ${block.title}`)
                  void navigate('/blocks')
                },
                onError: (error) => toast.error(error.message),
              })
            }}
          >
            Delete
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  )
}
