import type { components } from '@/api/schema'
import { formatWeight } from '@/lib/lifts'

import { STANDARD_BAR } from './request'

type BarSets = components['schemas']['BarSetsOut']

/** "Axle Bar", "Standard bar" or "35 lb bar". */
export function barName(group: BarSets): string {
  return (
    group.bar_label ?? (group.bar_weight === STANDARD_BAR ? 'Standard bar' : `${formatWeight(group.bar_weight)} bar`)
  )
}
