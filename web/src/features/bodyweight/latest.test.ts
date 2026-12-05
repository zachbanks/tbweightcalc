import { describe, expect, it } from 'vitest'

import { bodyweightDefaults, latestBodyweight } from './latest'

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
