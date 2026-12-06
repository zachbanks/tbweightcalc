import { expect, type Page, test } from '@playwright/test'

/**
 * The Current view (#82). Other tests save Blocks in parallel, and saving moves the Current Block, so
 * these tests point GET /blocks/current at their own Block. Week changes still go to the real API.
 */
async function showBlock(page: Page, title: string): Promise<number> {
  const saved = await page.request.post('/api/v1/blocks', {
    data: { title, start_date: '2026-12-07', lifts: [{ exercise: 'squat', one_rm_input: '400' }] },
  })
  expect(saved.status()).toBe(201)
  const { id } = (await saved.json()) as { id: number }
  await page.route('**/api/v1/blocks/current', async (route) => {
    const response = await route.fetch({
      url: route
        .request()
        .url()
        .replace(/current$/, String(id)),
    })
    await route.fulfill({ response })
  })
  return id
}

async function storedWeek(page: Page, id: number): Promise<number | null> {
  const block = (await (await page.request.get(`/api/v1/blocks/${String(id)}`)).json()) as {
    current_week: number | null
  }
  return block.current_week
}

test('no Block shows a way to make one', async ({ page }) => {
  await page.route('**/api/v1/blocks/current', (route) => route.fulfill({ json: null }))
  await page.goto('/')

  await expect(page.getByRole('heading', { name: 'No Current Block' })).toBeVisible()
  await page.getByRole('link', { name: 'Make a Block' }).click()
  await expect(page).toHaveURL(/\/new$/)
})

test('step through the weeks; the week is kept for next time', async ({ page }, testInfo) => {
  const id = await showBlock(page, `Current ${testInfo.project.name} ${String(Date.now())}`)
  await page.goto('/')

  await expect(page.getByRole('heading', { name: /Week 1/ })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Previous week' })).toBeDisabled()
  await expect(page.getByRole('region', { name: 'Squat' })).toBeVisible()

  await page.getByRole('button', { name: 'Next week' }).click()
  await expect(page.getByRole('heading', { name: /Week 2/ })).toBeVisible()
  await expect.poll(() => storedWeek(page, id)).toBe(2)

  await page.getByRole('radio', { name: 'Week 6' }).click()
  await expect(page.getByRole('heading', { name: /Week 6/ })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Next week' })).toBeDisabled()
  await expect(page.getByRole('button', { name: 'Next block' })).toBeVisible()
  await expect.poll(() => storedWeek(page, id)).toBe(6)

  await page.reload()
  await expect(page.getByRole('heading', { name: /Week 6/ })).toBeVisible()
})

test('a week picked offline is saved when back online', async ({ page, context }, testInfo) => {
  const id = await showBlock(page, `Offline ${testInfo.project.name} ${String(Date.now())}`)
  await page.goto('/')
  await expect(page.getByRole('heading', { name: /Week 1/ })).toBeVisible()

  await context.setOffline(true)
  await page.getByRole('button', { name: 'Next week' }).click()
  await expect(page.getByRole('heading', { name: /Week 2/ })).toBeVisible()
  expect(await storedWeek(page, id)).toBeNull()

  await context.setOffline(false)
  await expect.poll(() => storedWeek(page, id)).toBe(2)
})

test('focus on one Lift', async ({ page }, testInfo) => {
  await showBlock(page, `Focus ${testInfo.project.name} ${String(Date.now())}`)
  await page.goto('/')

  await page.getByRole('button', { name: 'Focus Squat' }).click()
  const focus = page.getByRole('dialog')
  await expect(focus.getByRole('heading', { name: 'Squat' })).toBeVisible()
  await expect(focus).toContainText('Week 1')
  await expect(focus.getByRole('list', { name: 'Squat sets' })).toContainText('lb')
  await expect(page).toHaveURL(/\?lift=squat$/)

  await page.keyboard.press('Escape')
  await expect(focus).toHaveCount(0)
  await expect(page).not.toHaveURL(/lift=/)
})

test('make a Block current from its details', async ({ page }, testInfo) => {
  const title = `Make current ${testInfo.project.name} ${String(Date.now())}`
  const saved = await page.request.post('/api/v1/blocks', {
    data: { title, lifts: [{ exercise: 'squat', one_rm_input: '400' }] },
  })
  const { id } = (await saved.json()) as { id: number }
  // Saving made it current; another test may move the flag at any time, so the page is shown it is not.
  await page.route(`**/api/v1/blocks/${String(id)}`, async (route) => {
    const response = await route.fetch()
    const block = (await response.json()) as Record<string, unknown>
    await route.fulfill({ response, json: { ...block, is_current: false } })
  })
  await page.goto(`/blocks/${String(id)}`)

  const made = page.waitForResponse((r) => r.url().endsWith(`/blocks/${String(id)}/current`))
  await page.getByRole('button', { name: 'Make current' }).click()
  expect((await made).status()).toBe(204)
  await expect(page.getByText('This is now the Current Block')).toBeVisible()
})
