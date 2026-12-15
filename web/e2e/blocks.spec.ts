import { expect, test } from '@playwright/test'

test('save a Block, find it in Blocks, reprint it, delete it', async ({ page }, testInfo) => {
  const title = `Test Block ${testInfo.project.name} ${String(Date.now())}`
  await page.goto('/new')
  await page.getByLabel('Squat 1RM').fill('400')
  await expect(page.getByTestId('week-6')).toBeVisible()

  await page.getByLabel('Custom name').check()
  await page.getByLabel('Name', { exact: true }).fill(title)
  await page.getByRole('button', { name: 'Save Block' }).click()
  await page.getByLabel('Start date').fill('2026-12-07')
  await page.getByRole('button', { name: 'Save', exact: true }).click()

  await expect(page.getByRole('heading', { name: title })).toBeVisible()
  await expect(page.getByText('Started Dec 7, 2026')).toBeVisible()
  await expect(page.getByTestId('week-6').getByRole('region', { name: 'Squat' })).toContainText('385 lb')

  await page.getByRole('link', { name: 'Blocks', exact: true }).first().click()
  const row = page.getByRole('link', { name: new RegExp(title) })
  await expect(row).toContainText('Squat 400 lb')
  await row.click()

  await page.getByRole('button', { name: 'Delete' }).click()
  await page.getByRole('alertdialog').getByRole('button', { name: 'Delete' }).click()
  await expect(page).toHaveURL(/\/blocks$/)
  await expect(page.getByRole('link', { name: new RegExp(title) })).toHaveCount(0)
})
