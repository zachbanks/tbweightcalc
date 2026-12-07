import { expect, test } from '@playwright/test'

test('add a named bar and use it for a lift', async ({ page }, testInfo) => {
  const name = `Axle ${testInfo.project.name}`
  await page.goto('/bars')
  await page.getByLabel('Name').fill(name)
  await page.getByLabel('Weight (lb)').fill('25')
  await page.getByRole('button', { name: 'Add' }).click()
  await expect(page.getByRole('list', { name: 'Saved bars' })).toContainText(name)

  await page.goto('/new')
  await page.getByLabel('Deadlift 1RM').fill('300')
  await page.getByRole('combobox', { name: 'Deadlift bar' }).click()
  await page.getByRole('option', { name: new RegExp(name) }).click()

  await expect(page.getByTestId('week-1')).toBeVisible()
  const deadlift = page.getByTestId('week-1').getByRole('region', { name: 'Deadlift' })
  await expect(deadlift).toContainText(`300 lb · ${name}`)

  await page.goto('/bars')
  await page.getByRole('button', { name: `Delete ${name}` }).click()
  await expect(page.getByRole('list', { name: 'Saved bars' })).not.toContainText(name)
})
