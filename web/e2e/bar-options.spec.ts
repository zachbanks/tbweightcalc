import { expect, test } from '@playwright/test'

test('a lift with a bar option shows the sets for each bar', async ({ page }) => {
  await page.goto('/new')
  await page.getByLabel('Squat 1RM').fill('400')

  await page.getByRole('button', { name: 'Add a bar for Squat' }).click()
  await page.getByRole('combobox', { name: 'Squat bar 2' }).click()
  await page.getByRole('option', { name: 'Other weight' }).click()
  await page.getByLabel('Squat bar 2 weight').fill('25')

  const squat = page.getByTestId('week-1').getByRole('region', { name: 'Squat' })
  await expect(squat.getByRole('list')).toHaveCount(2)
  const axle = squat.getByRole('list', { name: '25 lb bar' })
  await expect(axle.locator('li').first()).toContainText('25 lb')
  await expect(squat.getByRole('list', { name: 'Standard bar' }).locator('li').first()).toContainText('45 lb')

  await page.getByRole('button', { name: 'Remove Squat bar 2' }).click()
  await expect(squat.getByRole('list')).toHaveCount(1)
})

test('a weighted pull-up has no bar options', async ({ page }) => {
  await page.goto('/new')

  await expect(page.getByRole('button', { name: 'Add a bar for Weighted Pull-up' })).toHaveCount(0)
})

test('the Blocks list shows one chip per lift with its bars', async ({ page, request }, testInfo) => {
  const title = `Bars ${testInfo.project.name} ${Date.now()}`
  // Not Front or Zercher Squat: history.spec counts their 1RM entries, and a Block adds one.
  const lift = { exercise: 'overhead press', one_rm: 185, extra_bars: [{ bar_weight: 25, bar_label: 'Axle Bar' }] }
  const created = await request.post('/api/v1/blocks', { data: { title, start_date: '2026-12-07', lifts: [lift] } })
  expect(created.status()).toBe(201)

  await page.goto('/blocks')
  const row = page.getByRole('listitem').filter({ hasText: title })
  await expect(row).toContainText('Overhead Press 185 lb · Standard / Axle Bar')

  await request.delete(`/api/v1/blocks/${String(((await created.json()) as { id: number }).id)}`)
})
