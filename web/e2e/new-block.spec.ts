import { expect, test } from '@playwright/test'

test('typing a squat 1RM shows six week cards', async ({ page }) => {
  await page.goto('/')

  await page.getByLabel('Squat 1RM').fill('455')

  await expect(page.getByTestId(/^week-\d$/)).toHaveCount(6)
  const week1 = page.getByTestId('week-1')
  await expect(week1).toContainText('70%')
  await expect(week1.getByRole('region', { name: 'Squat' })).toContainText('455 lb')
})

test('results update when the 1RM changes', async ({ page }) => {
  await page.goto('/')
  const squat = page.getByTestId('week-6').getByRole('region', { name: 'Squat' })

  await page.getByLabel('Squat 1RM').fill('300')
  await expect(squat.locator('li').last()).toContainText('285 lb')

  await page.getByLabel('Squat 1RM').fill('400')
  await expect(squat.locator('li').last()).toContainText('385 lb')
})

test('weight inputs open the numeric keypad and are easy to tap', async ({ page }) => {
  await page.goto('/')
  const input = page.getByLabel('Squat 1RM')

  await expect(input).toHaveAttribute('inputmode', 'decimal')
  const box = await input.boundingBox()
  expect(box?.height).toBeGreaterThanOrEqual(44)
})

test('follows the system dark mode', async ({ page }) => {
  await page.emulateMedia({ colorScheme: 'dark' })
  await page.goto('/')

  await expect(page.locator('html')).toHaveClass(/dark/)
})
