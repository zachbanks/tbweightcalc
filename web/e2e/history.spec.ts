import { expect, test } from '@playwright/test'

test('add, edit and delete 1RM entries for a lift', async ({ page }, testInfo) => {
  // Each project uses its own lift: the projects share one database.
  const lift = testInfo.project.name === 'phone' ? 'Front Squat' : 'Zercher Squat'
  await page.goto('/new')
  await page.getByRole('link', { name: 'History' }).first().click()
  await expect(page.getByRole('heading', { name: '1RM History' })).toBeVisible()

  await page.getByRole('combobox', { name: 'Lift' }).click()
  await page.getByRole('option', { name: lift, exact: true }).click()
  const list = page.getByRole('list', { name: '1RM entries' })

  await page.getByRole('button', { name: 'Add 1RM' }).click()
  const dialog = page.getByRole('dialog')
  await dialog.getByRole('radio', { name: 'Estimated' }).click()
  await dialog.getByLabel('Date').fill('2026-10-01')
  await dialog.getByLabel('Weight (lb)').fill('300')
  await dialog.getByLabel('Reps').fill('5')
  await dialog.getByRole('button', { name: 'Save' }).click()
  await expect(list).toContainText('350 lb')
  await expect(list).toContainText('Estimated from 300 x 5')

  await page.getByRole('button', { name: 'Add 1RM' }).click()
  await dialog.getByLabel('Date').fill('2026-11-01')
  await dialog.getByLabel('1RM (lb)').fill('380')
  await dialog.getByLabel('Note').fill('Test day')
  await dialog.getByRole('button', { name: 'Save' }).click()
  await expect(list.getByRole('listitem')).toHaveCount(2)
  await expect(page.getByRole('img', { name: `${lift} 1RM chart` })).toBeVisible()

  await page.getByRole('button', { name: 'Edit entry Nov 1, 2026' }).click()
  await dialog.getByLabel('1RM (lb)').fill('385')
  await dialog.getByRole('button', { name: 'Save' }).click()
  await expect(list).toContainText('385 lb')
  await expect(list).toContainText('Test day')

  await page.getByRole('button', { name: 'Delete entry Oct 1, 2026' }).click()
  await page.getByRole('alertdialog').getByRole('button', { name: 'Delete' }).click()
  await expect(list.getByRole('listitem')).toHaveCount(1)
  await page.getByRole('button', { name: 'Delete entry Nov 1, 2026' }).click()
  await page.getByRole('alertdialog').getByRole('button', { name: 'Delete' }).click()
  await expect(list.getByRole('listitem')).toHaveCount(0)
})

test('a weighted pull-up entry keeps added weight and bodyweight apart', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== 'phone', 'one project is enough; they share one database')
  await page.goto('/history?lift=weighted%20pullup')
  await page.getByRole('button', { name: 'Add 1RM' }).click()
  const dialog = page.getByRole('dialog')
  await expect(dialog.getByLabel('Added weight (lb)')).toHaveAttribute('inputmode', 'decimal')
  await dialog.getByLabel('Date').fill('2026-09-01')
  await dialog.getByLabel('Added weight (lb)').fill('45')
  await dialog.getByLabel('Bodyweight (lb)').fill('200')
  await dialog.getByRole('button', { name: 'Save' }).click()

  const item = page.getByRole('list', { name: '1RM entries' }).getByRole('listitem').filter({ hasText: 'Sep 1, 2026' })
  await expect(item).toContainText('245 lb')
  await expect(item).toContainText('+45 lb at 200 lb bodyweight')
  await item.getByRole('button', { name: /Delete entry/ }).click()
  await page.getByRole('alertdialog').getByRole('button', { name: 'Delete' }).click()
  await expect(item).toHaveCount(0)
})
