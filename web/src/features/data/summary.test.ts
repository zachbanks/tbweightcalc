import { describe, expect, it } from 'vitest'

import { exportFilename, hasChanges, summaryLines } from './summary'

const count = (added: number, skipped = 0) => ({ added, skipped })

describe('summaryLines', () => {
  it('lists what will be added and skipped, and leaves out empty groups', () => {
    const lines = summaryLines({
      source: 'export',
      applied: false,
      blocks: count(2, 1),
      bars: count(1),
      bodyweight: count(0),
      one_rm_entries: count(3, 3),
      settings: 'replaced',
      errors: [],
    })

    expect(lines).toEqual([
      'Blocks: 2 new, 1 already here',
      'Bars: 1 new',
      '1RM entries: 3 new, 3 already here',
      'Settings: replaced',
    ])
  })

  it('says when nothing is new', () => {
    const lines = summaryLines({
      source: 'cli-sessions',
      applied: false,
      blocks: count(0, 4),
      bars: count(0),
      bodyweight: count(0),
      one_rm_entries: count(0),
      settings: 'none',
      errors: [],
    })

    expect(lines).toEqual(['Blocks: 4 already here'])
  })
})

describe('exportFilename', () => {
  it('names the file by date', () => {
    expect(exportFilename('2026-12-05')).toBe('tbweightcalc-export-2026-12-05.json')
  })
})

describe('hasChanges', () => {
  const report = {
    source: 'export' as const,
    applied: false,
    blocks: count(0, 2),
    bars: count(0),
    bodyweight: count(0),
    one_rm_entries: count(0),
    settings: 'unchanged' as const,
  }

  it('is false when everything is already here', () => {
    expect(hasChanges(report)).toBe(false)
  })

  it('is true for one new item or new settings', () => {
    expect(hasChanges({ ...report, bodyweight: count(1) })).toBe(true)
    expect(hasChanges({ ...report, settings: 'replaced' })).toBe(true)
  })
})
