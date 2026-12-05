import { defineConfig, devices } from '@playwright/test'

const PORT = Number(process.env.E2E_PWA_PORT ?? 8766)

/**
 * The service worker only runs in a production build, so these tests build the web app
 * and let the API serve it (same origin, as in Docker). Run: pnpm test:e2e:pwa
 */
export default defineConfig({
  testDir: './e2e-pwa',
  fullyParallel: false,
  workers: 1,
  forbidOnly: !!process.env.CI,
  reporter: process.env.CI ? 'github' : 'list',
  use: { baseURL: `http://127.0.0.1:${String(PORT)}`, trace: 'retain-on-failure', serviceWorkers: 'allow' },
  projects: [
    { name: 'phone', use: { ...devices['iPhone 15'], browserName: 'chromium' } },
    { name: 'desktop', use: { ...devices['Desktop Chrome'] } },
  ],
  webServer: {
    command: `pnpm build && cd .. && rm -rf web/test-results/pwa-data && uv run uvicorn tbweightcalc.api:create_app --factory --port ${String(PORT)}`,
    env: { DATA_DIR: 'web/test-results/pwa-data', WEB_DIST: 'web/dist' },
    url: `http://127.0.0.1:${String(PORT)}/api/v1/health`,
    timeout: 180_000,
    reuseExistingServer: !process.env.CI,
  },
})
