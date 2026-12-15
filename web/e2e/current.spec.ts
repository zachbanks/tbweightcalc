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

// Refetches can still be in flight when a test ends; drop the route so they don't raise stray errors.
test.afterEach(async ({ page }) => {
  await page.unrouteAll({ behavior: 'ignoreErrors' })
})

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

test('focus on one Lift, step to the next, and go back', async ({ page }, testInfo) => {
  const saved = await page.request.post('/api/v1/blocks', {
    data: {
      title: `Focus ${testInfo.project.name} ${String(Date.now())}`,
      lifts: [
        { exercise: 'squat', one_rm_input: '400', extra_bars: [{ bar_weight: 25, bar_label: 'Axle Bar' }] },
        { exercise: 'deadlift', one_rm_input: '450' },
      ],
    },
  })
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
  await page.goto('/')
  // The list shows the sets on each Bar.
  await expect(page.getByRole('region', { name: 'Squat' }).getByRole('list', { name: 'Axle Bar' })).toBeVisible()

  await page.getByRole('button', { name: 'Focus Squat' }).click()
  const focus = page.getByRole('dialog')
  await expect(focus.getByRole('heading', { name: 'Squat' })).toBeVisible()
  await expect(focus).toContainText('Week 1')
  await expect(page).toHaveURL(/\?lift=squat$/)
  await expect(focus.getByRole('button', { name: 'Previous lift' })).toBeDisabled()

  // The Bar toggle shows one Bar at a time.
  const sets = focus.getByRole('list', { name: 'Squat sets' })
  await expect(sets.locator('li').first()).toContainText('45 lb')
  await focus.getByRole('radio', { name: 'Axle Bar' }).click()
  await expect(sets.locator('li').first()).toContainText('25 lb')

  await focus.getByRole('button', { name: 'Next lift' }).click()
  await expect(focus.getByRole('heading', { name: 'Deadlift' })).toBeVisible()
  await expect(page).toHaveURL(/\?lift=deadlift$/)
  await expect(focus.getByRole('button', { name: 'Next lift' })).toBeDisabled()

  await page.reload()
  await expect(page.getByRole('dialog').getByRole('heading', { name: 'Deadlift' })).toBeVisible()

  await page.keyboard.press('Escape')
  await expect(page.getByRole('dialog')).toHaveCount(0)
  await expect(page).not.toHaveURL(/lift=/)

  await page.getByRole('button', { name: 'Focus Squat' }).click()
  await page.goBack()
  await expect(page.getByRole('dialog')).toHaveCount(0)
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

test('the Blocks list marks the Current Block', async ({ page }, testInfo) => {
  const title = `Badge ${testInfo.project.name} ${String(Date.now())}`
  const saved = await page.request.post('/api/v1/blocks', {
    data: { title, lifts: [{ exercise: 'squat', one_rm_input: '400' }] },
  })
  const { id } = (await saved.json()) as { id: number }
  // Pin the flag to this Block in the response, since other tests move it.
  await page.route('**/api/v1/blocks', async (route) => {
    const response = await route.fetch()
    const blocks = (await response.json()) as { id: number }[]
    await route.fulfill({ response, json: blocks.map((b) => ({ ...b, is_current: b.id === id })) })
  })
  await page.goto('/blocks')

  await expect(
    page.getByRole('listitem').filter({ hasText: title }).getByText('Current', { exact: true }),
  ).toBeVisible()
  await expect(page.getByRole('main').getByText('Current', { exact: true })).toHaveCount(1)
  await page.getByRole('link', { name: 'New Block' }).click()
  await expect(page).toHaveURL(/\/new$/)
})
