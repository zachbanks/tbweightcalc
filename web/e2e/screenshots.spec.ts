import { test } from '@playwright/test'

/** Not a check: saves screenshots of the filled-in screen for review (SCREENSHOTS=1 pnpm test:e2e screenshots). */
test.skip(!process.env.SCREENSHOTS, 'set SCREENSHOTS=1 to capture')

test('screenshots', async ({ page }, info) => {
  for (const scheme of ['light', 'dark'] as const) {
    await page.emulateMedia({ colorScheme: scheme })
    await page.goto('/new')
    await page.getByLabel('Squat 1RM').fill('455')
    await page.getByLabel('Bench Press 1RM').fill('250')
    await page.getByLabel('Deadlift 1RM').fill('300')
    await page.getByLabel('Weighted Pull-up added weight').fill('67')
    await page.getByLabel('Bodyweight').fill('200')
    await page.getByTestId('week-6').waitFor()
    await page.screenshot({ path: `test-results/screens/${info.project.name}-${scheme}.png`, fullPage: true })

    await page.goto('/tools')
    await page.getByLabel('Total weight').fill('187')
    await page.getByLabel('Weight lifted').fill('315')
    await page.getByLabel('Reps', { exact: true }).fill('5')
    await page.getByTestId('one-rm').waitFor()
    await page.getByTestId('plate-text').waitFor()
    await page.screenshot({ path: `test-results/screens/${info.project.name}-tools-${scheme}.png`, fullPage: true })

    await page.goto('/settings')
    await page.getByTestId('app-version').getByText(/\d/).waitFor()
    await page.screenshot({ path: `test-results/screens/${info.project.name}-settings-${scheme}.png`, fullPage: true })
  }
})
