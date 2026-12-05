import { ArrowLeft } from 'lucide-react'
import { Link, useLocation, useParams } from 'react-router'

import { Button } from '@/components/ui/button'
import { useBlock } from '@/features/blocks/queries'
import { latestBodyweight } from '@/features/bodyweight/latest'
import { useBodyweight } from '@/features/bodyweight/queries'
import { SaveBlockButton } from '@/features/blocks/save-block-button'
import { NewBlockScreen } from '@/features/new-block/new-block-screen'
import { useLiftCatalog } from '@/features/new-block/queries'
import { bodyweightLifts } from '@/features/new-block/request'

import { describeChanges, nextDraft, percentsFromSearch } from './next-block'

/** The next Block: a copy of a saved Block with changed 1RMs, open for review before saving. */
export function NextBlockScreen() {
  const id = Number(useParams().blockId)
  const { search } = useLocation()
  const block = useBlock(id)
  const catalog = useLiftCatalog()
  const bodyweight = useBodyweight()
  const changes = percentsFromSearch(new URLSearchParams(search))

  if (block.data === null) {
    return <p className="py-12 text-center text-muted-foreground">That Block no longer exists.</p>
  }
  if (block.isError || catalog.isError) {
    return <p className="text-destructive">{(block.error ?? catalog.error)?.message}</p>
  }
  // Wait for the bodyweight log so the pull-up starts from the latest bodyweight (the Block's if it fails).
  if (!block.data || !catalog.data || bodyweight.isPending) return null

  return (
    <div className="flex flex-col gap-4">
      <div className="mx-auto flex w-full max-w-6xl flex-col gap-1">
        <Button asChild variant="ghost" className="h-11 w-fit gap-2 px-2">
          <Link to={`/blocks/${String(id)}`}>
            <ArrowLeft /> {block.data.title}
          </Link>
        </Button>
        <h1 className="text-2xl font-semibold tracking-tight">Next block</h1>
        <p className="text-sm text-muted-foreground">
          From {block.data.title}. {describeChanges(changes)} Check the 1RMs, then save.
        </p>
      </div>
      <NewBlockScreen
        key={search}
        initial={nextDraft(
          block.data,
          changes,
          catalog.data.presets,
          bodyweightLifts(catalog.data.lifts),
          latestBodyweight(bodyweight.data)?.weight,
        )}
        actions={({ request }) => <SaveBlockButton request={request} />}
      />
    </div>
  )
}
