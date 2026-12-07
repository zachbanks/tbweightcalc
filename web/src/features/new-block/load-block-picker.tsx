import { useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'

import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { type BlockOut, blockQuery, useBlocks } from '@/features/blocks/queries'

/** Pick a saved Block to fill the form from. Hidden until there is a saved Block. */
export function LoadBlockPicker({ onLoad }: { onLoad: (block: BlockOut) => void }) {
  const blocks = useBlocks()
  const queryClient = useQueryClient()
  if (!blocks.data?.length) return null

  const load = async (id: string) => {
    try {
      const block = await queryClient.query(blockQuery(Number(id)))
      if (block) onLoad(block)
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Could not load the Block')
    }
  }

  return (
    // value="" so the picker goes back to its label after each load.
    <Select value="" onValueChange={(id) => void load(id)}>
      <SelectTrigger aria-label="Load from a Block" className="h-11 w-full data-[size=default]:h-11">
        <SelectValue placeholder="Load from a Block" />
      </SelectTrigger>
      <SelectContent>
        {blocks.data.map((block) => (
          <SelectItem key={block.id} value={String(block.id)}>
            {block.title}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  )
}
