import { Minus, Plus } from 'lucide-react'
import { type ComponentProps, useCallback, useEffect, useLayoutEffect, useRef } from 'react'

import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { cn } from '@/lib/utils'
import { type StepOptions, stepWeight, WEIGHT_STEP } from '@/lib/weight-step'

/** Hold a button this long before it repeats, then repeat this often (ms). */
const HOLD_DELAY = 400
const REPEAT_EVERY = 100

type Direction = 1 | -1

interface Props extends Omit<ComponentProps<'input'>, 'value' | 'onChange' | 'min' | 'name'> {
  value: string
  onChange: (value: string) => void
  /** Names the buttons, for example "Squat 1RM" gives "Increase Squat 1RM by 5 lb". */
  name: string
  /** Lowest weight the buttons step to; 5 unless 0 is a valid weight for the field. */
  min?: number
  /** Where an empty field starts; defaults to the placeholder. */
  fallback?: StepOptions['fallback']
  /** Classes for the input; className goes on the row. */
  inputClassName?: string
}

/** A weight with -/+ 5 lb buttons. The buttons are off while the field holds an expression ('300 + 5%', 'bw'). */
export function WeightInput({
  value,
  onChange,
  name,
  min = WEIGHT_STEP,
  fallback,
  placeholder,
  className,
  inputClassName,
  ...inputProps
}: Props) {
  const options: StepOptions = { min, fallback: fallback ?? placeholder }
  const latest = useRef({ value, onChange, options })
  useLayoutEffect(() => {
    latest.current = { value, onChange, options }
  })

  /** One step from the latest value; false when there is nowhere to go. */
  const step = useCallback((direction: Direction) => {
    const current = latest.current
    const next = stepWeight(current.value, direction, current.options)
    if (next === null || next === current.value) return false
    latest.current = { ...current, value: next }
    current.onChange(next)
    return true
  }, [])

  const timers = useRef<{ hold?: ReturnType<typeof setTimeout>; repeat?: ReturnType<typeof setInterval> }>({})
  const stop = useCallback(() => {
    clearTimeout(timers.current.hold)
    clearInterval(timers.current.repeat)
    timers.current = {}
  }, [])
  useEffect(() => stop, [stop])

  const press = (direction: Direction) => {
    stop()
    if (!step(direction)) return
    timers.current.hold = setTimeout(() => {
      if (!step(direction)) return
      timers.current.repeat = setInterval(() => {
        if (!step(direction)) stop()
      }, REPEAT_EVERY)
    }, HOLD_DELAY)
  }

  const button = (direction: Direction) => {
    const next = stepWeight(value, direction, options)
    const Icon = direction === 1 ? Plus : Minus
    return (
      <Button
        type="button"
        variant="outline"
        className="size-11 shrink-0 touch-manipulation"
        disabled={next === null || next === value}
        onPointerDown={(e) => {
          if (e.button === 0) press(direction)
        }}
        onPointerUp={stop}
        onPointerLeave={stop}
        onPointerCancel={stop}
        onContextMenu={(e) => {
          e.preventDefault()
        }}
        onClick={(e) => {
          // A pointer press already stepped; a keyboard (or assistive tech) click has no detail.
          if (e.detail === 0) step(direction)
        }}
      >
        <Icon aria-hidden />
        {/* The name is text, not aria-label, so getByLabel('Squat 1RM') still finds only the input. */}
        <span className="sr-only">
          {direction === 1 ? 'Increase' : 'Decrease'} {name} by {WEIGHT_STEP} lb
        </span>
      </Button>
    )
  }

  return (
    <div className={cn('flex min-w-0 gap-1', className)}>
      {button(-1)}
      <Input
        inputMode="decimal"
        autoComplete="off"
        {...inputProps}
        placeholder={placeholder}
        value={value}
        onChange={(e) => {
          onChange(e.target.value)
        }}
        className={cn('h-11 min-w-0 flex-1 text-center tabular-nums', inputClassName)}
      />
      {button(1)}
    </div>
  )
}
