import { describe, expect, it } from 'vitest'

import { bodyweightLifts, buildCalculateRequest, calculateErrorDetail, type LiftEntry, liftErrors } from './request'

const entry = (exercise: string, patch: Partial<LiftEntry> = {}): LiftEntry => ({
  exercise,
  oneRm: '',
  reps: '',
  bodyWeight: '',
  barWeight: '45',
  barLabel: '',
  ...patch,
})

describe('buildCalculateRequest', () => {
  it('sends the 1RM text for the server to read', () => {
    expect(buildCalculateRequest([entry('squat', { oneRm: '455' })], { title: 'Block 1', week: 'all' })).toEqual({
      lifts: [{ exercise: 'squat', one_rm_input: '455', bar_weight: 45 }],
      title: 'Block 1',
    })
  })

  it('joins weight and reps as "weight x reps"', () => {
    const request = buildCalculateRequest([entry('squat', { oneRm: '315', reps: '5' })], { title: '', week: 'all' })

    expect(request?.lifts[0]?.one_rm_input).toBe('315x5')
  })

  it('ignores reps of 1 or blank', () => {
    const request = buildCalculateRequest([entry('squat', { oneRm: '315', reps: '1' })], { title: '', week: 'all' })

    expect(request?.lifts[0]?.one_rm_input).toBe('315')
  })

  it('skips lifts with no 1RM yet and returns null when none are left', () => {
    const lifts = [entry('squat', { oneRm: '455' }), entry('deadlift')]

    expect(buildCalculateRequest(lifts, { title: '', week: 'all' })?.lifts).toHaveLength(1)
    expect(buildCalculateRequest([entry('squat', { oneRm: '  ' })], { title: '', week: 'all' })).toBeNull()
  })

  it('sends one week when a week is picked', () => {
    expect(buildCalculateRequest([entry('squat', { oneRm: '300' })], { title: '', week: 3 })?.weeks).toEqual([3])
  })

  it('sends bodyweight with the weighted pull-up and skips it until bodyweight is known', () => {
    const wpu = entry('weighted pullup', { oneRm: '45', reps: '3', bodyWeight: '200' })

    expect(buildCalculateRequest([wpu], { title: '', week: 'all' })?.lifts).toEqual([
      { exercise: 'weighted pullup', one_rm_input: '45x3', body_weight: 200, bar_weight: 45 },
    ])
    expect(buildCalculateRequest([{ ...wpu, bodyWeight: '' }], { title: '', week: 'all' })).toBeNull()
  })

  it('accepts "bw" as a pull-up input', () => {
    const wpu = entry('weighted pullup', { oneRm: 'bw', bodyWeight: '180' })

    expect(buildCalculateRequest([wpu], { title: '', week: 'all' })?.lifts[0]?.one_rm_input).toBe('bw')
  })

  it('uses the bar weight, falling back to 45 lb', () => {
    const lifts = [
      entry('squat', { oneRm: '300', barWeight: '35' }),
      entry('bench press', { oneRm: '200', barWeight: 'x' }),
    ]

    expect(buildCalculateRequest(lifts, { title: '', week: 'all' })?.lifts.map((l) => l.bar_weight)).toEqual([35, 45])
  })

  it('keeps an explicit 0 lb bar and treats blank or negative as 45 lb', () => {
    const lifts = [
      entry('squat', { oneRm: '300', barWeight: '0' }),
      entry('bench press', { oneRm: '200', barWeight: ' ' }),
      entry('deadlift', { oneRm: '400', barWeight: '-5' }),
    ]

    expect(buildCalculateRequest(lifts, { title: '', week: 'all' })?.lifts.map((l) => l.bar_weight)).toEqual([
      0, 45, 45,
    ])
  })
})

describe('bar options', () => {
  it('sends each extra bar with its weight and name', () => {
    const lift = entry('zercher squat', {
      oneRm: '307',
      extraBars: [
        { barWeight: '25', barLabel: 'Axle Bar' },
        { barWeight: '35', barLabel: '' },
      ],
    })

    expect(buildCalculateRequest([lift], { title: '', week: 'all' })?.lifts[0]).toMatchObject({
      bar_weight: 45,
      extra_bars: [{ bar_weight: 25, bar_label: 'Axle Bar' }, { bar_weight: 35 }],
    })
  })

  it('sends no extra bars for a bodyweight lift', () => {
    const lift = entry('weighted pullup', {
      oneRm: '45',
      bodyWeight: '200',
      extraBars: [{ barWeight: '25', barLabel: 'Axle Bar' }],
    })

    expect(buildCalculateRequest([lift], { title: '', week: 'all' })?.lifts[0]).not.toHaveProperty('extra_bars')
  })
})

describe('bar label', () => {
  it('sends a named bar with its weight', () => {
    const lift = entry('deadlift', { oneRm: '300', barWeight: '25', barLabel: 'Axle Bar' })

    expect(buildCalculateRequest([lift], { title: '', week: 'all' })?.lifts[0]).toMatchObject({
      bar_weight: 25,
      bar_label: 'Axle Bar',
    })
  })
})

describe('liftErrors', () => {
  it('maps API validation errors to the lift they belong to', () => {
    const lifts = [entry('squat', { oneRm: '300' }), entry('deadlift', { oneRm: 'lots' })]
    const request = buildCalculateRequest(lifts, { title: '', week: 'all' })
    const detail = [{ loc: ['body', 'lifts', 1], msg: "Value error, Can't read 'lots'. Use 455, 315x5" }]

    expect(liftErrors(request, detail)).toEqual({ deadlift: "Can't read 'lots'. Use 455, 315x5" })
  })

  it('ignores errors without a lift index', () => {
    expect(liftErrors(null, [{ loc: ['body'], msg: 'bad' }])).toEqual({})
  })
})

describe('calculateErrorDetail', () => {
  it('reads FastAPI validation issues', () => {
    const detail = [{ loc: ['body', 'lifts', 0], msg: 'Value error, bad' }]

    expect(calculateErrorDetail({ detail })).toEqual({ issues: detail, message: 'Value error, bad' })
  })

  it('shows a string detail (e.g. 401) as a general message with no issues', () => {
    expect(calculateErrorDetail({ detail: 'Not signed in' })).toEqual({ issues: [], message: 'Not signed in' })
  })

  it('skips malformed issues and falls back to a generic message', () => {
    const detail = [{ msg: 'no loc' }, { loc: 'body', msg: 'string loc' }, 'junk', null]

    expect(calculateErrorDetail({ detail })).toEqual({ issues: [], message: 'Could not calculate the program' })
    expect(calculateErrorDetail(undefined)).toEqual({ issues: [], message: 'Could not calculate the program' })
    expect(calculateErrorDetail('Internal Server Error')).toEqual({
      issues: [],
      message: 'Could not calculate the program',
    })
  })
})

describe('bodyweightLifts', () => {
  it('is the weighted pull-up and custom bodyweight lifts', () => {
    const lifts = [
      { exercise: 'squat', kind: 'barbell' },
      { exercise: 'weighted pullup', kind: 'wpu' },
      { exercise: 'Weighted Dip', kind: 'wpu' },
    ]
    expect([...bodyweightLifts(lifts)].sort()).toEqual(['Weighted Dip', 'weighted pullup'])
    expect([...bodyweightLifts(undefined)]).toEqual(['weighted pullup'])
  })

  it('sends bodyweight with a custom bodyweight lift', () => {
    const bodyweight = bodyweightLifts([{ exercise: 'Weighted Dip', kind: 'wpu' }])
    const dip = entry('Weighted Dip', { oneRm: '45', bodyWeight: '200' })
    expect(buildCalculateRequest([dip], { title: '', week: 'all', bodyweight })?.lifts).toEqual([
      { exercise: 'Weighted Dip', one_rm_input: '45', bar_weight: 45, body_weight: 200 },
    ])
    expect(buildCalculateRequest([{ ...dip, bodyWeight: '' }], { title: '', week: 'all', bodyweight })).toBeNull()
  })
})
