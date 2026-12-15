import { expect, test } from '@playwright/test'

/** The browser's local date as YYYY-MM-DD. */
function today(): string {
  const now = new Date()
  return `${String(now.getFullYear())}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`
}

test('save a Block not started, then give it a start and an end date', async ({ page }, testInfo) => {
  const title = `Dates ${testInfo.project.name} ${String(Date.now())}`
  await page.goto('/new')
  await page.getByLabel('Squat 1RM').fill('400')
  await page.getByLabel('Custom name').check()
  await page.getByLabel('Name', { exact: true }).fill(title)
  await page.getByRole('button', { name: 'Save Block' }).click()
  await page.getByLabel('Not Started').check()
  await expect(page.getByLabel('Start Date')).toBeDisabled()
  await page.getByRole('button', { name: 'Save', exact: true }).click()

  await expect(page.getByRole('heading', { name: title })).toBeVisible()
  await expect(page.getByText('Not started')).toBeVisible()

  await page.getByRole('button', { name: 'Edit Dates' }).click()
  const dialog = page.getByRole('dialog')
  await dialog.getByLabel('Start Date').fill('2026-01-05')
  await dialog.getByLabel('End Date').fill('2026-01-04')
  await expect(dialog.getByText('The end date is before the start date')).toBeVisible()
  await expect(dialog.getByRole('button', { name: 'Save' })).toBeDisabled()
  await dialog.getByLabel('End Date').fill('2026-02-16')
  await dialog.getByRole('button', { name: 'Save' }).click()

  await expect(page.getByText('Jan 5, 2026 – Feb 16, 2026')).toBeVisible()
  await page.getByRole('link', { name: 'Blocks', exact: true }).first().click()
  await expect(page.getByRole('link', { name: new RegExp(title) })).toContainText('Jan 5, 2026 – Feb 16, 2026')
})

test('Finish Block on the last Week sets the end date to today', async ({ page }, testInfo) => {
  const saved = await page.request.post('/api/v1/blocks', {
    data: {
      title: `Finish ${testInfo.project.name} ${String(Date.now())}`,
      start_date: '2026-12-07',
      lifts: [{ exercise: 'squat', one_rm_input: '400' }],
    },
  })
  const { id } = (await saved.json()) as { id: number }
  await page.request.put(`/api/v1/blocks/${String(id)}/week`, { data: { week: 6 } })
  // Other tests save Blocks in parallel, so point the Current view at this one.
  await page.route('**/api/v1/blocks/current', async (route) => {
    const response = await route.fetch({
      url: route
        .request()
        .url()
        .replace(/current$/, String(id)),
    })
    await route.fulfill({ response })
  })
  await page.goto('/')

  await page.getByRole('button', { name: 'Finish Block' }).click()

  await expect(page.getByText(/Dec 7, 2026 – /)).toBeVisible()
  await expect(page.getByRole('button', { name: 'Finish Block' })).toHaveCount(0)
  const block = (await (await page.request.get(`/api/v1/blocks/${String(id)}`)).json()) as { end_date: string | null }
  expect(block.end_date).toBe(today())
  // Background refetches may still be in flight; drop the route so they don't error after the test.
  await page.unrouteAll({ behavior: 'ignoreErrors' })
})
