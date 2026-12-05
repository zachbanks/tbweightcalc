import { describe, expect, it } from 'vitest'

import {
  buildEntryRequest,
  chartPoints,
  emptyForm,
  describeEntry,
  type EntryForm,
  formFromEntry,
  type OneRmEntry,
} from './entry'

const form = (patch: Partial<EntryForm> = {}): EntryForm => ({
  exercise: 'squat',
  kind: 'tested',
  date: '2026-12-01',
  weight: '400',
  reps: '',
  change: '',
  changeUnit: 'lb',
  bodyWeight: '',
  note: '',
  ...patch,
})

const entry = (patch: Partial<OneRmEntry> = {}): OneRmEntry => ({
  id: 1,
  exercise: 'squat',
  entry_date: '2026-12-01',
  kind: 'tested',
  weight: 400,
  body_weight: null,
  one_rm: 400,
  reps: null,
  base: null,
  change: null,
  change_unit: null,
  note: '',
  block_id: null,
  ...patch,
})

describe('buildEntryRequest', () => {
  it('sends a tested 1RM', () => {
    expect(buildEntryRequest(form({ note: ' Meet ' }))).toEqual({
      exercise: 'squat',
      kind: 'tested',
      entry_date: '2026-12-01',
      weight: 400,
      note: 'Meet',
    })
  })

  it('sends weight x reps for an estimate', () => {
    expect(buildEntryRequest(form({ kind: 'estimated', weight: '300', reps: '5' }))).toMatchObject({
      kind: 'estimated',
      weight: 300,
      reps: 5,
    })
  })

  it('sends base and change for an adjustment', () => {
    expect(
      buildEntryRequest(form({ kind: 'adjusted', weight: '300', change: '-2.5', changeUnit: 'percent' })),
    ).toMatchObject({ kind: 'adjusted', weight: 300, change: -2.5, change_unit: 'percent' })
  })

  it('sends bodyweight for the weighted pull-up and accepts 0 added weight', () => {
    expect(buildEntryRequest(form({ exercise: 'weighted pullup', weight: '0', bodyWeight: '200' }))).toMatchObject({
      weight: 0,
      body_weight: 200,
    })
  })

  it('sends bodyweight for a custom bodyweight lift', () => {
    const form = { ...emptyForm('Weighted Dip', '2026-10-01', '200'), weight: '0' }
    expect(buildEntryRequest(form, true)).toMatchObject({ exercise: 'Weighted Dip', weight: 0, body_weight: 200 })
    expect(buildEntryRequest(form, false)).toBeNull()
  })

  it('sends a null date when the date is blank so the server uses today', () => {
    expect(buildEntryRequest(form({ date: '' }))?.entry_date).toBeNull()
    expect(buildEntryRequest(form({ date: '  ' }))?.entry_date).toBeNull()
  })

  it('returns null until the form is complete', () => {
    expect(buildEntryRequest(form({ weight: '' }))).toBeNull()
    expect(buildEntryRequest(form({ weight: '0' }))).toBeNull()
    expect(buildEntryRequest(form({ kind: 'estimated', reps: '' }))).toBeNull()
    expect(buildEntryRequest(form({ kind: 'adjusted', change: 'abc' }))).toBeNull()
    expect(buildEntryRequest(form({ exercise: 'weighted pullup', bodyWeight: '' }))).toBeNull()
  })
})

describe('formFromEntry', () => {
  it('restores the inputs of an estimate', () => {
    expect(formFromEntry(entry({ kind: 'estimated', weight: 350, base: 300, reps: 5 }))).toMatchObject({
      kind: 'estimated',
      weight: '300',
      reps: '5',
    })
  })

  it('restores an adjustment and the pull-up bodyweight', () => {
    expect(
      formFromEntry(
        entry({
          exercise: 'weighted pullup',
          kind: 'adjusted',
          weight: 50,
          body_weight: 200,
          base: 45,
          change: 5,
          change_unit: 'lb',
        }),
      ),
    ).toMatchObject({ kind: 'adjusted', weight: '45', change: '5', changeUnit: 'lb', bodyWeight: '200' })
  })

  it('edits an entry from a Block as a tested 1RM', () => {
    expect(formFromEntry(entry({ kind: 'block', weight: 405, note: 'Block 1' }))).toMatchObject({
      kind: 'tested',
      weight: '405',
      note: 'Block 1',
    })
  })
})

describe('chartPoints', () => {
  it('lists one lift oldest first', () => {
    const entries = [
      entry({ id: 3, entry_date: '2027-01-01', one_rm: 410 }),
      entry({ id: 2, exercise: 'deadlift', one_rm: 500 }),
      entry({ id: 1, entry_date: '2026-10-01', one_rm: 380 }),
    ]
    expect(chartPoints(entries, 'squat')).toEqual([
      { id: 1, date: '2026-10-01', oneRm: 380 },
      { id: 3, date: '2027-01-01', oneRm: 410 },
    ])
  })
})

describe('describeEntry', () => {
  it('says how the 1RM was found', () => {
    expect(describeEntry(entry())).toBe('Tested')
    expect(describeEntry(entry({ kind: 'estimated', base: 300, reps: 5 }))).toBe('Estimated from 300 x 5')
    expect(describeEntry(entry({ kind: 'adjusted', base: 300, change: 2.5, change_unit: 'percent' }))).toBe(
      'Adjusted 300 + 2.5%',
    )
    expect(describeEntry(entry({ kind: 'adjusted', base: 300, change: -10, change_unit: 'lb' }))).toBe(
      'Adjusted 300 - 10 lb',
    )
    expect(describeEntry(entry({ kind: 'block' }))).toBe('From a Block')
  })
})
