import { describe, expect, it } from 'vitest'

import { DATE_FORMATS, formatTitle, previewWeight } from './preview'

const DEFAULTS = {
  weight_unit: 'lbs',
  show_weight_decimals: false,
  bar_indicator: 'bar',
  title_template: 'Tactical Barbell Max Strength: {date}',
  date_format: '%Y-%m-%d',
} as const

describe('previewWeight', () => {
  it('formats like the CLI', () => {
    expect(previewWeight(135, DEFAULTS)).toBe('135 lbs')
    expect(previewWeight(135, { ...DEFAULTS, weight_unit: 'pounds_sign' })).toBe('135#')
    expect(previewWeight(135, { ...DEFAULTS, weight_unit: 'pounds' })).toBe('135 pounds')
  })

  it('shows decimals when asked, and always for a fraction', () => {
    expect(previewWeight(135, { ...DEFAULTS, show_weight_decimals: true })).toBe('135.0 lbs')
    expect(previewWeight(137.5, DEFAULTS)).toBe('137.5 lbs')
  })
})

describe('formatTitle', () => {
  it('puts the date in the template', () => {
    expect(formatTitle(DEFAULTS, '2026-01-21')).toBe('Tactical Barbell Max Strength: 2026-01-21')
  })

  it('supports every date format choice', () => {
    const titles = DATE_FORMATS.map((f) =>
      formatTitle({ title_template: '{date}', date_format: f.value }, '2026-01-07'),
    )
    expect(titles).toEqual([
      '2026-01-07',
      '01/07/2026',
      '07/01/2026',
      'January 07, 2026',
      'Jan 07, 2026',
      '07 January 2026',
    ])
  })

  it('fills {year} and {n} (a sample Block number) like the server', () => {
    expect(formatTitle({ title_template: 'TB{year}-{n}', date_format: '%Y-%m-%d' }, '2026-01-21')).toBe('TB2026-01')
  })

  it('leaves a template without {date} as is', () => {
    expect(formatTitle({ title_template: 'My Block', date_format: '%Y-%m-%d' }, '2026-01-21')).toBe('My Block')
  })
})
