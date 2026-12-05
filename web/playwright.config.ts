import { defineConfig, devices } from '@playwright/test'

const API_PORT = Number(process.env.E2E_API_PORT ?? 8765)
const WEB_PORT = Number(process.env.E2E_WEB_PORT ?? 5174)

/** Runs the real API and the Vite dev server, then drives the app at phone and desktop sizes. */
export default defineConfig({
  testDir: './e2e',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  reporter: process.env.CI ? 'github' : 'list',
  use: { baseURL: `http://localhost:${WEB_PORT}`, trace: 'retain-on-failure' },
  projects: [
    { name: 'phone', use: { ...devices['iPhone 15'], browserName: 'chromium' } },
    { name: 'desktop', use: { ...devices['Desktop Chrome'] } },
  ],
  webServer: [
    {
      // A fresh database per run so saved Blocks from earlier runs never leak into tests.
      command: `rm -rf web/test-results/data && uv run uvicorn tbweightcalc.api:create_app --factory --port ${API_PORT}`,
      env: { DATA_DIR: 'web/test-results/data' },
      cwd: '..',
      url: `http://127.0.0.1:${API_PORT}/api/v1/health`,
      reuseExistingServer: !process.env.CI,
    },
    {
      command: `pnpm exec vite --port ${WEB_PORT} --strictPort`,
      env: { TBCALC_API_URL: `http://127.0.0.1:${API_PORT}` },
      url: `http://localhost:${WEB_PORT}`,
      reuseExistingServer: !process.env.CI,
    },
  ],
})
