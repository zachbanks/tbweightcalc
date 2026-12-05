import { WifiOff } from 'lucide-react'

import { useOnline } from '@/lib/use-online'

/** Tells the user that saved Blocks still open, but changes wait for a connection. */
export function OfflineBanner() {
  const online = useOnline()
  if (online) return null
  return (
    <div
      role="status"
      className="flex items-center gap-2 border-b border-amber-500/40 bg-amber-500/15 px-4 py-2 text-sm text-amber-900 dark:text-amber-200"
    >
      <WifiOff className="size-4 shrink-0" />
      You are offline. You can open saved Blocks. You cannot save or change data.
    </div>
  )
}
