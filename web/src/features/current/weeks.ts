/**
 * Week rules for the Current view (#82): stepping through a Block's own Weeks, which Week to show, and
 * the weeks picked offline that the server has not stored yet.
 */

/** The Week ``delta`` steps from ``current`` in ``weeks``, stopping at the ends (no wrap). */
export function stepWeek(weeks: number[], current: number, delta: 1 | -1): number {
  const index = weeks.indexOf(current)
  if (index === -1) return weeks[0] ?? current
  const next = Math.min(Math.max(index + delta, 0), weeks.length - 1)
  return weeks[next] ?? current
}

/**
 * The Week to show: a pending (not yet saved) week, else the server's Current Week, else the first Week.
 * A week the Block does not have is skipped.
 */
export function weekToShow(weeks: number[], serverWeek: number | null, pendingWeek: number | null): number {
  for (const week of [pendingWeek, serverWeek]) {
    if (week !== null && weeks.includes(week)) return week
  }
  return weeks[0] ?? 1
}

export interface PendingWeek {
  blockId: number
  week: number
}

const PENDING_KEY = 'tbcalc.pending-weeks'

type PendingMap = Record<string, number>

function readMap(): PendingMap {
  try {
    const parsed: unknown = JSON.parse(localStorage.getItem(PENDING_KEY) ?? '{}')
    if (typeof parsed !== 'object' || parsed === null || Array.isArray(parsed)) return {}
    return Object.fromEntries(
      Object.entries(parsed as Record<string, unknown>).filter(
        (entry): entry is [string, number] => Number.isInteger(entry[1]) && /^\d+$/.test(entry[0]),
      ),
    )
  } catch {
    return {} // bad JSON or storage blocked: nothing is pending
  }
}

function writeMap(map: PendingMap): void {
  try {
    if (Object.keys(map).length === 0) localStorage.removeItem(PENDING_KEY)
    else localStorage.setItem(PENDING_KEY, JSON.stringify(map))
  } catch {
    // Storage blocked: the week shows until reload but is not kept for a later sync.
  }
}

/** Keep ``week`` for ``blockId`` until the server has it. */
export function savePendingWeek(blockId: number, week: number): void {
  writeMap({ ...readMap(), [String(blockId)]: week })
}

export function readPendingWeek(blockId: number): number | null {
  return readMap()[String(blockId)] ?? null
}

/** Forget the pending week once the server has ``week``. A newer week picked meanwhile stays. */
export function clearPendingWeek(blockId: number, week: number): void {
  const map = readMap()
  if (map[String(blockId)] !== week) return
  writeMap(Object.fromEntries(Object.entries(map).filter(([id]) => id !== String(blockId))))
}

export function pendingWeeks(): PendingWeek[] {
  return Object.entries(readMap()).map(([blockId, week]) => ({ blockId: Number(blockId), week }))
}
