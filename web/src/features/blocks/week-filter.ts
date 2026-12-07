/** Week filter for the Block view (#92): show one Week, or all of them. */

export type WeekFilter = number | 'all'

/** The ``week`` URL param as a filter: one of ``weeks``, else all. */
export function weekFromSearch(param: string | null, weeks: number[]): WeekFilter {
  const week = Number(param)
  return param !== null && weeks.includes(week) ? week : 'all'
}

/** The Weeks to show for ``filter``. */
export function shownWeeks<T extends { number: number }>(weeks: T[], filter: WeekFilter): T[] {
  return filter === 'all' ? weeks : weeks.filter((week) => week.number === filter)
}
