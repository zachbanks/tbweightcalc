import { expect, test } from '@playwright/test'

test('typing a squat 1RM shows six week cards', async ({ page }) => {
  await page.goto('/new')

  await page.getByLabel('Squat 1RM').fill('455')

  await expect(page.getByTestId(/^week-\d$/)).toHaveCount(6)
  const week1 = page.getByTestId('week-1')
  await expect(week1).toContainText('70%')
  await expect(week1.getByRole('region', { name: 'Squat' })).toContainText('455 lb')
})

test('results update when the 1RM changes', async ({ page }) => {
  await page.goto('/new')
  const squat = page.getByTestId('week-6').getByRole('region', { name: 'Squat' })

  await page.getByLabel('Squat 1RM').fill('300')
  await expect(squat.locator('li').last()).toContainText('285 lb')

  await page.getByLabel('Squat 1RM').fill('400')
  await expect(squat.locator('li').last()).toContainText('385 lb')
})

test('weight inputs open the numeric keypad and are easy to tap', async ({ page }) => {
  await page.goto('/new')
  const input = page.getByLabel('Squat 1RM')

  await expect(input).toHaveAttribute('inputmode', 'decimal')
  const box = await input.boundingBox()
  expect(box?.height).toBeGreaterThanOrEqual(44)
})

test('follows the system dark mode', async ({ page }) => {
  await page.emulateMedia({ colorScheme: 'dark' })
  await page.goto('/new')

  await expect(page.locator('html')).toHaveClass(/dark/)
})

test('weight x reps resolves to a 1RM shown next to the lift', async ({ page }) => {
  await page.goto('/new')

  await page.getByLabel('Squat 1RM').fill('315')
  await page.getByLabel('Squat reps').fill('5')

  await expect(page.getByRole('group', { name: 'Squat' })).toContainText('1RM 368 lb')
})

test('an unreadable 1RM shows an error next to that lift', async ({ page }) => {
  await page.goto('/new')

  await page.getByLabel('Squat 1RM').fill('300')
  await page.getByLabel('Deadlift 1RM').fill('3..5')

  await expect(page.getByRole('group', { name: 'Deadlift' }).getByRole('alert')).toContainText("Can't read")
  await expect(page.getByLabel('Deadlift 1RM')).toHaveAttribute('aria-invalid', 'true')
})

test('custom lifts, one week and a lighter bar', async ({ page }) => {
  await page.goto('/new')

  await page.getByRole('radio', { name: 'Custom' }).click()
  await page.getByRole('checkbox', { name: 'Bench Press', exact: true }).click()
  await page.getByRole('checkbox', { name: 'Deadlift', exact: true }).click()
  await page.getByRole('checkbox', { name: 'Overhead Press', exact: true }).click()
  await page.getByLabel('Overhead Press 1RM').fill('150')
  await page.getByRole('combobox', { name: 'Overhead Press bar' }).click()
  await page.getByRole('option', { name: 'Other weight' }).click()
  await page.getByLabel('Overhead Press bar weight').fill('35')
  await page.getByRole('radio', { name: 'Week 2' }).click()

  await expect(page.getByTestId(/^week-\d$/)).toHaveCount(1)
  const ohp = page.getByTestId('week-2').getByRole('region', { name: 'Overhead Press' })
  await expect(ohp.locator('li').first()).toContainText('35 lb')
})

test('weighted pull-up uses added weight and bodyweight', async ({ page }) => {
  await page.goto('/new')

  await page.getByLabel('Weighted Pull-up added weight').fill('45')
  await page.getByLabel('Weighted Pull-up reps').fill('3')
  await page.getByLabel('Bodyweight').fill('200')

  await expect(page.getByRole('group', { name: 'Weighted Pull-up' })).toContainText('1RM 270 lb')
})
