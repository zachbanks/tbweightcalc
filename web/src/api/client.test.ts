import { describe, expect, it } from 'vitest'

import { api, newRequestId } from './client'

describe('api client', () => {
  it('sends a new X-Request-ID with each call', async () => {
    const seen: (string | null)[] = []
    const fetchStub = (request: Request) => {
      seen.push(request.headers.get('X-Request-ID'))
      return Promise.resolve(new Response('{"status":"ok"}', { headers: { 'Content-Type': 'application/json' } }))
    }
    // jsdom has no page origin, so the calls get an absolute base URL.
    const options = { baseUrl: 'http://localhost', fetch: fetchStub }

    await api.GET('/api/v1/health', options)
    await api.GET('/api/v1/health', options)

    expect(seen[0]).toMatch(/^[a-f0-9]{16}$/)
    expect(seen[1]).toMatch(/^[a-f0-9]{16}$/)
    expect(seen[0]).not.toBe(seen[1])
  })

  it('makes 16-character hex request IDs', () => {
    expect(newRequestId()).toMatch(/^[a-f0-9]{16}$/)
  })
})
