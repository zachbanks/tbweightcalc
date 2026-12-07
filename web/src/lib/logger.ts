/**
 * The web app's logger (#82). Coding standards section 5: levels, event names, flat ID-style context.
 *
 * Every line goes to the console; debug lines only in debug mode (Settings, per device). Warn and error
 * lines are also batched to POST /api/v1/client-logs, so problems on a phone reach the server log.
 * Sending is best-effort: dropped offline, at most 20 lines a minute.
 *
 *     log.info('week.changed', { block_id: 3, week: 2 })
 *
 * Never put weights, bodyweight, titles, logins or secrets in a context.
 */
import { api } from '@/api/client'
import { readDeviceFlag } from '@/lib/device-flags'

export type LogContext = Record<string, string | number | boolean>

export interface ClientLogEntry {
  level: 'warn' | 'error'
  event: string
  message: string
  context: LogContext
}

type ConsoleLike = Pick<Console, 'debug' | 'info' | 'warn' | 'error'>

export interface LoggerDeps {
  send: (entries: ClientLogEntry[]) => Promise<void>
  isDebug: () => boolean
  isOnline: () => boolean
  now: () => number
  console: ConsoleLike
}

export interface Logger {
  debug: (event: string, context?: LogContext) => void
  info: (event: string, context?: LogContext) => void
  warn: (event: string, context?: LogContext, error?: unknown) => void
  error: (event: string, context?: LogContext, error?: unknown) => void
}

const FLUSH_DELAY_MS = 2000
const MAX_PER_MINUTE = 20
const MINUTE_MS = 60_000
const MAX_MESSAGE = 500

export function createLogger(deps: LoggerDeps): Logger {
  let queue: ClientLogEntry[] = []
  let timer: ReturnType<typeof setTimeout> | undefined
  let sentTimes: number[] = []

  function flush() {
    timer = undefined
    const entries = queue
    queue = []
    if (entries.length === 0) return
    // Best-effort: a failed send must never break the app or log again (that could loop).
    deps.send(entries).catch(() => undefined)
  }

  function enqueue(entry: ClientLogEntry) {
    if (!deps.isOnline()) return
    const now = deps.now()
    sentTimes = sentTimes.filter((t) => now - t < MINUTE_MS)
    if (sentTimes.length >= MAX_PER_MINUTE) return
    sentTimes.push(now)
    queue.push(entry)
    timer ??= setTimeout(flush, FLUSH_DELAY_MS)
  }

  function report(level: ClientLogEntry['level'], event: string, context: LogContext = {}, error?: unknown) {
    deps.console[level](event, context, ...(error === undefined ? [] : [error]))
    enqueue({ level, event, message: describe(error).slice(0, MAX_MESSAGE), context })
  }

  return {
    debug: (event, context = {}) => {
      if (deps.isDebug()) deps.console.debug(event, context)
    },
    info: (event, context = {}) => {
      deps.console.info(event, context)
    },
    warn: (event, context, error) => {
      report('warn', event, context, error)
    },
    error: (event, context, error) => {
      report('error', event, context, error)
    },
  }
}

function describe(error: unknown): string {
  if (error === undefined) return ''
  if (error instanceof Error) return `${error.name}: ${error.message}`
  // Other values could hold user data (a form value, a response body), so only their type is kept.
  return typeof error === 'string' ? error : `non-error ${typeof error}`
}

async function sendToServer(entries: ClientLogEntry[]): Promise<void> {
  await api.POST('/api/v1/client-logs', { body: { entries } })
}

export const log: Logger = createLogger({
  send: sendToServer,
  isDebug: () => readDeviceFlag('debug'),
  isOnline: () => navigator.onLine,
  now: () => Date.now(),
  console,
})
