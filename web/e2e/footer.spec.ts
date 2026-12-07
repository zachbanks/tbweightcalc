import { expect, test } from '@playwright/test'

test('sidebar footer shows the app version and a small disclaimer', async ({ page, request }, testInfo) => {
  test.skip(testInfo.project.name !== 'desktop', 'the sidebar footer shows from md up')
  const about = (await (await request.get('/api/v1/about')).json()) as { version: string }

  await page.goto('/')
  const footer = page.getByTestId('app-footer')

  await expect(footer).toContainText('Unofficial. Not affiliated with Tactical Barbell.')
  await expect(footer).toContainText(`v${about.version}`)
  const fontSize = await footer.evaluate((el) => parseFloat(getComputedStyle(el).fontSize))
  expect(fontSize).toBeLessThanOrEqual(10)
})
