import { Plus, X } from 'lucide-react'

import { Button } from '@/components/ui/button'
import type { Bar } from '@/features/bars/queries'

import { BarPicker } from './bar-picker'
import { type BarChoice, MAX_BAR_OPTIONS, STANDARD_BAR } from './request'

interface Props {
  /** Prefix for field ids, from the exercise. */
  id: string
  /** The lift's display name. */
  name: string
  extraBars: BarChoice[]
  bars: Bar[]
  onChange: (extraBars: BarChoice[]) => void
}

/** The bar options of one lift: more bars to show the sets for, each removable, up to the API's limit. */
export function BarOptions({ id, name, extraBars, bars, onChange }: Props) {
  const update = (index: number, patch: Partial<BarChoice>) => {
    onChange(extraBars.map((bar, i) => (i === index ? { ...bar, ...patch } : bar)))
  }

  return (
    <>
      {extraBars.map((bar, index) => {
        const label = `Bar ${String(index + 2)}`
        const barName = `${name} bar ${String(index + 2)}`
        return (
          <BarPicker
            key={index}
            id={`${id}-bar-${String(index + 2)}`}
            name={barName}
            label={label}
            entry={bar}
            bars={bars}
            onChange={(patch) => {
              update(index, patch)
            }}
          >
            <Button
              type="button"
              variant="ghost"
              size="icon"
              className="size-11"
              aria-label={`Remove ${barName}`}
              onClick={() => {
                onChange(extraBars.filter((_, i) => i !== index))
              }}
            >
              <X />
            </Button>
          </BarPicker>
        )
      })}
      {extraBars.length < MAX_BAR_OPTIONS && (
        <Button
          type="button"
          variant="link"
          className="h-11 w-fit px-1"
          aria-label={`Add a bar for ${name}`}
          onClick={() => {
            onChange([...extraBars, { barWeight: String(STANDARD_BAR), barLabel: '' }])
          }}
        >
          <Plus />
          Add a bar
        </Button>
      )}
    </>
  )
}
