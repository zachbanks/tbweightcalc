import { expect, test, type Page } from '@playwright/test'

async function saveBlock(page: Page, title: string): Promise<number> {
  const response = await page.request.post('/api/v1/blocks', {
    data: { title, start_date: '2026-12-07', lifts: [{ exercise: 'squat', one_rm: 400 }] },
  })
  return ((await response.json()) as { id: number }).id
}

test('regenerate a Block with no changes', async ({ page }, testInfo) => {
  const title = `Regen ${testInfo.project.name} ${String(Date.now())}`
  const id = await saveBlock(page, title)
  await page.goto(`/blocks/${String(id)}`)

  await page.getByRole('button', { name: 'Regenerate' }).click()
  const dialog = page.getByRole('dialog')
  await expect(dialog).toContainText('No sets change')
  await dialog.getByRole('button', { name: 'Replace' }).click()

  await expect(dialog).toBeHidden()
  await expect(page.getByText(`Regenerated ${title}`)).toBeVisible()
  await expect(page.getByTestId('week-6').getByRole('region', { name: 'Squat' })).toContainText('385 lb')
})

test('the preview lists changed sets; cancel changes nothing', async ({ page }, testInfo) => {
  const id = await saveBlock(page, `Regen diff ${testInfo.project.name} ${String(Date.now())}`)
  const regenerate = `**/api/v1/blocks/${String(id)}/regenerate`
  // A real stale snapshot needs older math, so add a change to the real preview.
  await page.route(regenerate, async (route) => {
    if (route.request().method() !== 'GET') return route.continue()
    const response = await route.fetch()
    const preview = (await response.json()) as Record<string, unknown>
    const before = { set_rep: '(3-5) x 5', weight: 345, plate_breakdown: '(45 x 3) 15', is_top_set: true }
    const after = { ...before, weight: 340, plate_breakdown: '(45 x 3) 10 2.5' }
    await route.fulfill({
      response,
      json: { ...preview, changes: [{ week: 6, exercise: 'squat', set_number: 4, before, after }] },
    })
  })
  const posts: string[] = []
  page.on('request', (request) => {
    if (request.method() === 'POST' && request.url().endsWith('/regenerate')) posts.push(request.url())
  })

  await page.goto(`/blocks/${String(id)}`)
  await page.getByRole('button', { name: 'Regenerate' }).click()
  const dialog = page.getByRole('dialog')
  await expect(dialog).toContainText('1 set changes')
  const row = dialog.getByRole('listitem').filter({ hasText: 'Squat' })
  await expect(row).toContainText('Set 4')
  await expect(row).toContainText('(3-5) x 5 · 345 lb')
  await expect(row).toContainText('(3-5) x 5 · 340 lb')
  const replace = dialog.getByRole('button', { name: 'Replace' })
  // The dialog zooms in, so wait for its full size.
  await expect.poll(async () => (await replace.boundingBox())?.height).toBeGreaterThanOrEqual(44)

  await dialog.getByRole('button', { name: 'Cancel' }).click()
  await expect(dialog).toBeHidden()
  expect(posts).toEqual([])
})
