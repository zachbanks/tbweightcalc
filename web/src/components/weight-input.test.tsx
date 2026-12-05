import { act, fireEvent, render, screen } from '@testing-library/react'
import { useState } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { WeightInput } from './weight-input'

function Harness({ initial, min, placeholder }: { initial: string; min?: number; placeholder?: string }) {
  const [value, setValue] = useState(initial)
  return (
    <WeightInput
      aria-label="Squat 1RM"
      name="Squat 1RM"
      value={value}
      onChange={setValue}
      min={min}
      placeholder={placeholder}
    />
  )
}

const input = () => screen.getByRole('textbox', { name: 'Squat 1RM' })
const plus = () => screen.getByRole('button', { name: 'Increase Squat 1RM by 5 lb' })
const minus = () => screen.getByRole('button', { name: 'Decrease Squat 1RM by 5 lb' })

describe('WeightInput', () => {
  beforeEach(() => {
    vi.useFakeTimers()
  })
  afterEach(() => {
    vi.useRealTimers()
  })

  it('keeps the decimal keypad and steps once per click', () => {
    render(<Harness initial="225" />)
    expect(input()).toHaveAttribute('inputmode', 'decimal')

    fireEvent.click(plus())
    expect(input()).toHaveValue('230')
    fireEvent.click(minus())
    fireEvent.click(minus())
    expect(input()).toHaveValue('220')
  })

  it('starts an empty field from the placeholder', () => {
    render(<Harness initial="" placeholder="455" />)
    fireEvent.click(plus())
    expect(input()).toHaveValue('455')
  })

  it('disables the buttons for an expression', () => {
    render(<Harness initial="300 + 5%" />)
    expect(plus()).toBeDisabled()
    expect(minus()).toBeDisabled()
  })

  it('disables minus at the minimum', () => {
    render(<Harness initial="0" min={0} />)
    expect(minus()).toBeDisabled()
    expect(plus()).toBeEnabled()
  })

  it('repeats while held and stops on release', () => {
    render(<Harness initial="100" />)
    fireEvent.pointerDown(plus(), { button: 0 })
    expect(input()).toHaveValue('105')

    act(() => {
      vi.advanceTimersByTime(399)
    })
    expect(input()).toHaveValue('105')
    act(() => {
      vi.advanceTimersByTime(1 + 300)
    })
    expect(input()).toHaveValue('125')

    fireEvent.pointerUp(plus())
    // The click that follows a press does not step again.
    fireEvent.click(plus(), { detail: 1 })
    act(() => {
      vi.advanceTimersByTime(1000)
    })
    expect(input()).toHaveValue('125')
  })

  it('stops repeating when the pointer leaves', () => {
    render(<Harness initial="100" />)
    fireEvent.pointerDown(minus(), { button: 0 })
    act(() => {
      vi.advanceTimersByTime(450)
    })
    fireEvent.pointerLeave(minus())
    act(() => {
      vi.advanceTimersByTime(1000)
    })
    expect(input()).toHaveValue('90')
  })

  it('stops repeating at the minimum', () => {
    render(<Harness initial="20" />)
    fireEvent.pointerDown(minus(), { button: 0 })
    act(() => {
      vi.advanceTimersByTime(2000)
    })
    expect(input()).toHaveValue('5')
  })
})
