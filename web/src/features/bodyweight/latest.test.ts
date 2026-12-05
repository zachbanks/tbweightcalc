import { describe, expect, it } from 'vitest'

import {
  bodyweightAge,
  bodyweightDefaults,
  bodyweightHint,
  entryOn,
  latestBodyweight,
  STALE_AFTER_DAYS,
} from './latest'

const entry = (id: number, measured_on: string, weight: number) => ({ id, measured_on, weight })

describe('latestBodyweight', () => {
  it('picks the entry with the latest date', () => {
    const entries = [entry(1, '2026-11-01', 205), entry(2, '2026-12-01', 200), entry(3, '2026-11-15', 202)]
    expect(latestBodyweight(entries)?.weight).toBe(200)
  })

  it('picks the newest entry when two share a date', () => {
    expect(latestBodyweight([entry(4, '2026-12-01', 199), entry(5, '2026-12-01', 198)])?.weight).toBe(198)
  })

  it('returns undefined with no entries', () => {
    expect(latestBodyweight([])).toBeUndefined()
    expect(latestBodyweight(undefined)).toBeUndefined()
  })
})

describe('bodyweightDefaults', () => {
  it('prefills the bodyweight from the latest entry', () => {
    expect(bodyweightDefaults([entry(1, '2026-12-01', 201.5)])).toEqual({ bodyWeight: '201.5' })
  })

  it('prefills nothing with no entries', () => {
    expect(bodyweightDefaults([])).toEqual({})
  })
})

describe('bodyweightAge', () => {
  it('gives the days since the entry and a label', () => {
    expect(bodyweightAge(entry(1, '2026-12-01', 200), '2026-12-05')).toEqual({
      days: 4,
      ago: '4 days ago',
      stale: false,
    })
  })

  it('is stale only when older than 30 days', () => {
    expect(STALE_AFTER_DAYS).toBe(30)
    expect(bodyweightAge(entry(1, '2026-11-05', 200), '2026-12-05').stale).toBe(false)
    expect(bodyweightAge(entry(1, '2026-11-04', 200), '2026-12-05')).toEqual({
      days: 31,
      ago: '31 days ago',
      stale: true,
    })
  })
})

describe('entryOn', () => {
  it("finds the newest entry for a date, so Settings updates today's entry", () => {
    const entries = [entry(1, '2026-12-05', 200), entry(2, '2026-12-04', 201), entry(3, '2026-12-05', 199)]
    expect(entryOn(entries, '2026-12-05')?.id).toBe(3)
  })

  it('returns undefined when nothing was logged that day', () => {
    expect(entryOn([entry(1, '2026-12-04', 200)], '2026-12-05')).toBeUndefined()
    expect(entryOn(undefined, '2026-12-05')).toBeUndefined()
  })
})

describe('bodyweightHint', () => {
  const latest = entry(1, '2026-12-01', 200.5)

  it('says where an autofilled value came from', () => {
    expect(bodyweightHint('200.5', latest, '2026-12-05')).toEqual({
      text: 'From your log, Dec 1, 2026',
      stale: false,
    })
  })

  it('warns when the logged bodyweight is older than 30 days', () => {
    expect(bodyweightHint('200.5', latest, '2027-01-15')).toEqual({
      text: 'From your log, Dec 1, 2026 (45 days ago). Update it in Settings.',
      stale: true,
    })
  })

  it('shows nothing once the value no longer matches the log', () => {
    expect(bodyweightHint('205', latest, '2026-12-05')).toBeNull()
    expect(bodyweightHint('', latest, '2026-12-05')).toBeNull()
    expect(bodyweightHint('200', undefined, '2026-12-05')).toBeNull()
  })

  it('matches the same number typed differently', () => {
    expect(bodyweightHint(' 200.50 ', latest, '2026-12-05')).not.toBeNull()
  })
})
