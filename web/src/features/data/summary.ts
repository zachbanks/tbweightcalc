import type { components } from '@/api/schema'

export type ImportReport = components['schemas']['ImportReport']
type Count = components['schemas']['ImportCount']

const GROUPS = [
  ['blocks', 'Blocks'],
  ['bars', 'Bars'],
  ['bodyweight', 'Bodyweight'],
  ['one_rm_entries', '1RM entries'],
] as const

function countText({ added = 0, skipped = 0 }: Count): string {
  const parts = []
  if (added) parts.push(`${String(added)} new`)
  if (skipped) parts.push(`${String(skipped)} already here`)
  return parts.join(', ')
}

/** One line per group that has something in it, for the import preview. */
export function summaryLines(report: ImportReport): string[] {
  const lines = GROUPS.flatMap(([key, label]) => {
    const text = countText(report[key])
    return text ? [`${label}: ${text}`] : []
  })
  if (report.settings !== 'none') lines.push(`Settings: ${report.settings}`)
  return lines
}

/** True when applying the import would change anything. */
export function hasChanges(report: ImportReport): boolean {
  return report.settings === 'replaced' || GROUPS.some(([key]) => (report[key].added ?? 0) > 0)
}

export function exportFilename(day: string): string {
  return `tbweightcalc-export-${day}.json`
}
