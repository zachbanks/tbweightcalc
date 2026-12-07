import { expect, type Page, test } from '@playwright/test'

interface Entry {
  id: number
  measured_on: string
  weight: number
}

const LOG_URL = '/api/v1/bodyweight'

/** Local YYYY-MM-DD for n days ago. */
function isoDaysAgo(days: number): string {
  const date = new Date()
  date.setDate(date.getDate() - days)
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${String(date.getFullYear())}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
}

function formatDate(iso: string): string {
  const [year = 0, month = 1, day = 1] = iso.split('-').map(Number)
  return new Intl.DateTimeFormat('en-US', { month: 'short', day: 'numeric', year: 'numeric' }).format(
    new Date(year, month - 1, day),
  )
}

/** Serve a one-entry bodyweight log so the dates are known (the projects share one database). */
async function mockLog(page: Page, entry: Entry) {
  await page.route(`**${LOG_URL}`, async (route) => {
    if (route.request().method() === 'GET') await route.fulfill({ json: [entry] })
    else await route.continue()
  })
}

test('Settings saves the bodyweight for today, then updates that entry', async ({ page, request }, testInfo) => {
  test.skip(testInfo.project.name !== 'phone', 'one project is enough; they share one database')
  const today = isoDaysAgo(0)
  const todays = async () =>
    ((await (await request.get(LOG_URL)).json()) as Entry[]).filter((e) => e.measured_on === today)

  try {
    await page.goto('/settings')
    const card = page.getByRole('region', { name: 'Bodyweight' })
    const input = card.getByLabel('Bodyweight (lb)')
    const save = card.getByRole('button', { name: 'Save bodyweight' })
    await expect(input).toHaveAttribute('inputmode', 'decimal')
    for (const control of [input, save, card.getByRole('link', { name: 'Bodyweight log' })]) {
      expect((await control.boundingBox())?.height).toBeGreaterThanOrEqual(44)
    }

    await input.fill('187.5')
    await save.click()
    await expect(page.getByText('Saved 187.5 lb')).toBeVisible()
    await expect(input).toHaveValue('')
    expect((await todays()).map((e) => e.weight)).toEqual([187.5])

    await input.fill('186')
    await save.click()
    await expect(page.getByText('Saved 186 lb')).toBeVisible()
    expect((await todays()).map((e) => e.weight)).toEqual([186])

    // Another test may log a later date at the same time; compare with whatever is latest now.
    await expect(async () => {
      const latest = ((await (await request.get(LOG_URL)).json()) as Entry[]).at(0)
      await page.reload()
      await expect(page.getByTestId('current-bodyweight')).toContainText(`${String(latest?.weight)} lb`, {
        timeout: 2000,
      })
    }).toPass()
  } finally {
    for (const entry of await todays()) await request.delete(`${LOG_URL}/${String(entry.id)}`)
  }
})

test('Settings shows the current bodyweight and how old it is', async ({ page }) => {
  const measured = isoDaysAgo(3)
  await mockLog(page, { id: 1, measured_on: measured, weight: 201 })
  await page.goto('/settings')

  // The Bodyweight card comes first.
  await expect(page.getByRole('region').first()).toHaveAccessibleName('Bodyweight')
  const current = page.getByTestId('current-bodyweight')
  await expect(current).toContainText('201 lb')
  await expect(current).toContainText(`Updated ${formatDate(measured)} (3 days ago)`)
  await expect(current.locator('[data-stale]')).toHaveAttribute('data-stale', 'false')
})

test('Settings warns about a bodyweight older than 30 days', async ({ page }) => {
  await mockLog(page, { id: 1, measured_on: isoDaysAgo(45), weight: 201 })
  await page.goto('/settings')
  const current = page.getByTestId('current-bodyweight')
  await expect(current).toContainText('(45 days ago)')
  await expect(current.locator('[data-stale]')).toHaveAttribute('data-stale', 'true')
})

test('Save bodyweight is disabled offline', async ({ page, context }) => {
  await page.goto('/settings')
  const card = page.getByRole('region', { name: 'Bodyweight' })
  await card.getByLabel('Bodyweight (lb)').fill('190')
  await expect(card.getByRole('button', { name: 'Save bodyweight' })).toBeEnabled()
  await context.setOffline(true)
  await expect(card.getByRole('button', { name: 'Save bodyweight' })).toBeDisabled()
  await context.setOffline(false)
})

test('New Block autofills the pull-up bodyweight with a hint', async ({ page }) => {
  const measured = isoDaysAgo(2)
  await mockLog(page, { id: 1, measured_on: measured, weight: 199.5 })
  await page.goto('/new')

  const field = page.getByLabel('Bodyweight', { exact: true })
  await expect(field).toHaveValue('199.5')
  await expect(field).toHaveAccessibleDescription(`From your log, ${formatDate(measured)}`)
  await expect(page.getByText(`From your log, ${formatDate(measured)}`)).toHaveAttribute('data-stale', 'false')

  // The hint goes away once the field no longer holds the logged value.
  await field.fill('205')
  await expect(page.getByText(/From your log/)).toHaveCount(0)
})

test('New Block warns when the logged bodyweight is old', async ({ page }) => {
  const measured = isoDaysAgo(40)
  await mockLog(page, { id: 1, measured_on: measured, weight: 199.5 })
  await page.goto('/new')
  const hint = page.getByText(`From your log, ${formatDate(measured)} (40 days ago). Update it in Settings.`)
  await expect(hint).toHaveAttribute('data-stale', 'true')
})

test('the pull-up 1RM entry dialog autofills the logged bodyweight', async ({ page }) => {
  const measured = isoDaysAgo(1)
  await mockLog(page, { id: 1, measured_on: measured, weight: 203 })
  await page.goto('/history?lift=weighted%20pullup')
  await expect(page.getByRole('heading', { name: '1RM History' })).toBeVisible()
  await page.getByRole('button', { name: 'Add 1RM' }).click()

  const dialog = page.getByRole('dialog')
  const field = dialog.getByLabel('Bodyweight (lb)')
  await expect(field).toHaveValue('203')
  await expect(field).toHaveAttribute('inputmode', 'decimal')
  await expect(field).toHaveAccessibleDescription(`From your log, ${formatDate(measured)}`)
})
