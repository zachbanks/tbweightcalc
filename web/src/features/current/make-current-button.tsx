import { Check, Pin } from 'lucide-react'
import { toast } from 'sonner'

import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import type { BlockOut } from '@/features/blocks/queries'

import { useMakeCurrent } from './queries'

/** "Make current" on a Block that is not the Current Block; a badge on the one that is. */
export function MakeCurrentButton({ block }: { block: BlockOut }) {
  const makeCurrent = useMakeCurrent()
  if (block.is_current) {
    return (
      <Badge variant="secondary" className="h-11 gap-1.5 px-3 text-sm">
        <Check className="size-4" /> Current
      </Badge>
    )
  }
  return (
    <Button
      variant="outline"
      className="h-11 gap-2"
      disabled={makeCurrent.isPending}
      onClick={() => {
        makeCurrent.mutate(block.id, {
          onSuccess: () => toast.success('This is now the Current Block'),
          onError: (error) => toast.error(error.message),
        })
      }}
    >
      <Pin /> Make current
    </Button>
  )
}
