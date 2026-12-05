import createClient from 'openapi-fetch'

import type { paths } from './schema'

/** Typed API client. Same origin: Vite proxies /api in dev, FastAPI serves both in production. */
export const api = createClient<paths>({ baseUrl: '/' })
