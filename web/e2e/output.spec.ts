import { expect, test } from '@playwright/test'

test.beforeEach(async ({ page, context }) => {
  await context.grantPermissions(['clipboard-read', 'clipboard-write'])
  await page.goto('/new')
  await page.getByLabel('Squat 1RM').fill('455')
  await page.getByLabel('Custom name').check()
  await page.getByLabel('Name', { exact: true }).fill('Output Test')
  await expect(page.getByTestId('week-6')).toBeVisible()
})

test('Download PDF saves a named PDF', async ({ page }) => {
  const downloading = page.waitForEvent('download')
  await page.getByRole('button', { name: 'Download PDF' }).click()
  const download = await downloading

  expect(download.suggestedFilename()).toBe('output-test.pdf')
  await expect(page.getByText('PDF downloaded')).toBeVisible()
})

test('Copy for Notes and Copy Markdown put the text on the clipboard', async ({ page }) => {
  await page.getByRole('button', { name: 'Copy for Notes' }).click()
  await expect(page.getByText('Copied for Notes')).toBeVisible()
  expect(await page.evaluate(() => navigator.clipboard.readText())).toMatch(/^Output Test/)

  await page.getByRole('button', { name: 'Copy Markdown' }).click()
  await expect(page.getByText('Copied Markdown')).toBeVisible()
  expect(await page.evaluate(() => navigator.clipboard.readText())).toMatch(/^# Output Test/)
})

test('Share hands the PDF to the system share sheet when it is available', async ({ page }) => {
  await page.addInitScript(() => {
    const shared: { name: string; type: string; size: number }[] = []
    Object.assign(window, { shared })
    Object.assign(navigator, {
      canShare: () => true,
      share: (data: { files: File[] }) => {
        shared.push(...data.files.map((f) => ({ name: f.name, type: f.type, size: f.size })))
        return Promise.resolve()
      },
    })
  })
  await page.reload()
  await page.getByLabel('Squat 1RM').fill('455')
  await page.getByLabel('Custom name').check()
  await page.getByLabel('Name', { exact: true }).fill('Output Test')

  await page.getByRole('button', { name: 'Share' }).click()

  await expect
    .poll(() => page.evaluate(() => (window as unknown as { shared: { name: string }[] }).shared))
    .toEqual([expect.objectContaining({ name: 'output-test.pdf', type: 'application/pdf' })])
})
