import createClient from 'openapi-fetch'

import type { paths } from './schema'

export const REQUEST_ID_HEADER = 'X-Request-ID'

/** Typed API client. Same origin: Vite proxies /api in dev, FastAPI serves both in production. */
export const api = createClient<paths>({ baseUrl: '/' })

// A new request ID per call, so a browser log line and the server's lines for that call share an ID.
api.use({
  onRequest({ request }) {
    if (!request.headers.has(REQUEST_ID_HEADER)) request.headers.set(REQUEST_ID_HEADER, newRequestId())
    return request
  },
})

/** 16 hex characters. crypto.getRandomValues works on plain http too, where randomUUID does not. */
export function newRequestId(): string {
  const bytes = crypto.getRandomValues(new Uint8Array(8))
  return Array.from(bytes, (b) => b.toString(16).padStart(2, '0')).join('')
}
