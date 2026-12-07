import { expect, test } from '@playwright/test'

test('the Block view shows one Week at a time, or all Weeks', async ({ page }, testInfo) => {
  const created = await page.request.post('/api/v1/blocks', {
    data: {
      title: `Weeks ${testInfo.project.name} ${String(Date.now())}`,
      lifts: [{ exercise: 'squat', one_rm: 400 }],
    },
  })
  const { id } = (await created.json()) as { id: number }
  await page.goto(`/blocks/${String(id)}`)
  const filter = page.getByRole('radiogroup', { name: 'Show week' })
  await expect(filter.getByRole('radio', { name: 'All weeks' })).toBeChecked()
  await expect(page.getByTestId(/^week-\d$/)).toHaveCount(6)

  await filter.getByRole('radio', { name: 'Week 3' }).click()
  await expect(page.getByTestId(/^week-\d$/)).toHaveCount(1)
  await expect(page.getByTestId('week-3')).toBeVisible()
  await expect(page).toHaveURL(/\?week=3$/)

  await page.reload()
  await expect(page.getByTestId(/^week-\d$/)).toHaveCount(1)
  await expect(page.getByTestId('week-3')).toBeVisible()

  await filter.getByRole('radio', { name: 'All weeks' }).click()
  await expect(page.getByTestId(/^week-\d$/)).toHaveCount(6)
  await expect(page).not.toHaveURL(/week=/)

  // Fits a small phone: the filter never makes the page scroll sideways.
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)
  expect(overflow).toBeLessThanOrEqual(0)
})

test('a week the Block does not have shows all Weeks', async ({ page }, testInfo) => {
  const created = await page.request.post('/api/v1/blocks', {
    data: {
      title: `Bad week ${testInfo.project.name} ${String(Date.now())}`,
      lifts: [{ exercise: 'squat', one_rm: 400 }],
    },
  })
  const { id } = (await created.json()) as { id: number }

  await page.goto(`/blocks/${String(id)}?week=9`)

  await expect(page.getByTestId(/^week-\d$/)).toHaveCount(6)
  await expect(
    page.getByRole('radiogroup', { name: 'Show week' }).getByRole('radio', { name: 'All weeks' }),
  ).toBeChecked()
})
