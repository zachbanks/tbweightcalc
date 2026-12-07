import type { components } from '@/api/schema'

type SettingsSchema = components['schemas']['OutputSettings']
/** Settings as the server returns them: every field set. */
export type OutputSettings = Required<SettingsSchema>
export type DateFormat = OutputSettings['date_format']
export type WeightUnit = OutputSettings['weight_unit']

export const WEIGHT_UNITS: { value: WeightUnit; label: string }[] = [
  { value: 'lbs', label: 'lbs' },
  { value: 'pounds_sign', label: '#' },
  { value: 'pounds', label: 'pounds' },
]

export const DATE_FORMATS: { value: DateFormat; label: string }[] = [
  { value: '%Y-%m-%d', label: '2026-01-21' },
  { value: '%m/%d/%Y', label: '01/21/2026' },
  { value: '%d/%m/%Y', label: '21/01/2026' },
  { value: '%B %d, %Y', label: 'January 21, 2026' },
  { value: '%b %d, %Y', label: 'Jan 21, 2026' },
  { value: '%d %B %Y', label: '21 January 2026' },
]

export const DEFAULT_SETTINGS: OutputSettings = {
  weight_unit: 'lbs',
  show_weight_decimals: false,
  bar_indicator: 'bar',
  title_template: 'Tactical Barbell Max Strength: {date}',
  date_format: '%Y-%m-%d',
}

/** Fill any field the schema marks optional (the server always sends all of them). */
export function withDefaults(settings: SettingsSchema): OutputSettings {
  return { ...DEFAULT_SETTINGS, ...settings }
}

const UNIT_TEXT: Record<WeightUnit, (n: string) => string> = {
  lbs: (n) => `${n} lbs`,
  pounds_sign: (n) => `${n}#`,
  pounds: (n) => `${n} pounds`,
}

/** A weight as the server prints it in text, Markdown and PDF output. */
export function previewWeight(lb: number, settings: Pick<OutputSettings, 'weight_unit' | 'show_weight_decimals'>) {
  const whole = Number.isInteger(lb)
  const number = whole ? (settings.show_weight_decimals ? lb.toFixed(1) : String(lb)) : String(lb)
  return UNIT_TEXT[settings.weight_unit](number)
}

const MONTHS = [
  'January',
  'February',
  'March',
  'April',
  'May',
  'June',
  'July',
  'August',
  'September',
  'October',
  'November',
  'December',
]

/**
 * The title template filled in as the server does it: {date} (strftime), {year}, and {n} as a sample
 * Block number (the server counts the real one from your Blocks).
 */
export function formatTitle(
  settings: Pick<OutputSettings, 'title_template' | 'date_format'>,
  iso: string,
  number = '01',
): string {
  const [year = '', month = '01', day = '01'] = iso.split('-')
  const name = MONTHS[Number(month) - 1] ?? ''
  const codes: Record<string, string> = { Y: year, m: month, d: day, B: name, b: name.slice(0, 3) }
  const date = settings.date_format.replace(/%([YmdBb])/g, (_, code: string) => codes[code] ?? '')
  return settings.title_template.replaceAll('{date}', date).replaceAll('{year}', year).replaceAll('{n}', number)
}
