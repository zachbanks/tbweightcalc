import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { type ClientLogEntry, createLogger, type LoggerDeps } from './logger'

function setup(overrides: Partial<LoggerDeps> = {}) {
  const sent: ClientLogEntry[][] = []
  const lines: { level: string; args: unknown[] }[] = []
  const deps: LoggerDeps = {
    send: (entries) => {
      sent.push(entries)
      return Promise.resolve()
    },
    isDebug: () => false,
    isOnline: () => true,
    now: () => Date.now(),
    console: {
      debug: (...args: unknown[]) => lines.push({ level: 'debug', args }),
      info: (...args: unknown[]) => lines.push({ level: 'info', args }),
      warn: (...args: unknown[]) => lines.push({ level: 'warn', args }),
      error: (...args: unknown[]) => lines.push({ level: 'error', args }),
    },
    ...overrides,
  }
  return { log: createLogger(deps), sent, lines }
}

describe('logger', () => {
  beforeEach(() => {
    vi.useFakeTimers()
  })
  afterEach(() => {
    vi.useRealTimers()
  })

  it('hides debug lines unless debug mode is on', () => {
    const quiet = setup()
    quiet.log.debug('week.viewed', { week: 2 })
    expect(quiet.lines).toEqual([])

    const loud = setup({ isDebug: () => true })
    loud.log.debug('week.viewed', { week: 2 })
    expect(loud.lines).toEqual([{ level: 'debug', args: ['week.viewed', { week: 2 }] }])
  })

  it('writes info to the console and does not send it', async () => {
    const { log, lines, sent } = setup()

    log.info('week.changed', { block_id: 1, week: 3 })
    await vi.advanceTimersByTimeAsync(5000)

    expect(lines).toEqual([{ level: 'info', args: ['week.changed', { block_id: 1, week: 3 }] }])
    expect(sent).toEqual([])
  })

  it('sends warnings and errors in one batch', async () => {
    const { log, sent } = setup()

    log.warn('wakelock.denied')
    log.error('week.sync_failed', { block_id: 4 }, new Error('offline'))
    expect(sent).toEqual([])
    await vi.advanceTimersByTimeAsync(2000)

    expect(sent).toEqual([
      [
        { level: 'warn', event: 'wakelock.denied', message: '', context: {} },
        { level: 'error', event: 'week.sync_failed', message: 'Error: offline', context: { block_id: 4 } },
      ],
    ])
  })

  it('sends at most 20 lines a minute', async () => {
    let clock = 0
    const { log, sent } = setup({ now: () => clock })

    for (let i = 0; i < 25; i++) log.warn('loop')
    await vi.advanceTimersByTimeAsync(2000)
    expect(sent.flat()).toHaveLength(20)

    clock = 61_000
    log.warn('later')
    await vi.advanceTimersByTimeAsync(2000)
    expect(sent.flat().at(-1)?.event).toBe('later')
  })

  it('drops lines while offline', async () => {
    const { log, sent, lines } = setup({ isOnline: () => false })

    log.error('week.sync_failed')
    await vi.advanceTimersByTimeAsync(2000)

    expect(sent).toEqual([])
    expect(lines).toHaveLength(1)
  })

  it('does not throw when sending fails', async () => {
    const { log } = setup({ send: () => Promise.reject(new Error('down')) })

    log.error('x')
    await vi.advanceTimersByTimeAsync(2000)
  })

  it('caps the message length', async () => {
    const { log, sent } = setup()

    log.error('x', {}, 'm'.repeat(600))
    await vi.advanceTimersByTimeAsync(2000)

    expect(sent[0]?.[0]?.message).toHaveLength(500)
  })
})
