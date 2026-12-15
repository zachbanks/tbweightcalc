import { expect, test } from '@playwright/test'

// Desktop: the sidebar. Phone: the Settings card, since Log took the Tools tab.
test('Tools is reachable from the nav or Settings', async ({ page }) => {
  await page.goto('/settings')

  await page.getByRole('link', { name: 'Tools' }).filter({ visible: true }).first().click()

  await expect(page).toHaveURL(/\/tools$/)
  await expect(page.getByRole('heading', { name: 'Tools', level: 1 })).toBeVisible()
})

test('plate calculator shows plates per side as you type', async ({ page }) => {
  await page.goto('/tools')
  const card = page.getByRole('region', { name: 'Plate calculator' })

  await page.getByLabel('Total weight').fill('320')

  await expect(card.getByTestId('plate-text')).toHaveText('(45 x 3) 2.5')
  await expect(card.getByTestId('plate-chip')).toHaveCount(4)

  await page.getByLabel('Bar weight').fill('35')
  await page.getByLabel('Total weight').fill('187')
  await expect(card.getByTestId('plate-text')).toHaveText('45 25 5')
  await expect(card).toContainText('2 lb short')
})

test('plate calculator: just the bar, and a weight below the bar', async ({ page }) => {
  await page.goto('/tools')
  const card = page.getByRole('region', { name: 'Plate calculator' })

  await page.getByLabel('Total weight').fill('45')
  await expect(card.getByTestId('plate-text')).toHaveText('Bar')

  await page.getByLabel('Total weight').fill('40')
  await expect(card.getByRole('alert')).toContainText('at least the bar')
})

test('1RM estimator shows the 1RM and a percentage table', async ({ page }) => {
  await page.goto('/tools')
  const card = page.getByRole('region', { name: '1RM estimator' })

  await page.getByLabel('Weight lifted').fill('315')
  await page.getByLabel('Reps', { exact: true }).fill('5')

  await expect(card.getByTestId('one-rm')).toHaveText('368 lb')
  await expect(card.getByRole('row', { name: /^70%/ })).toContainText('260 lb')
  await expect(card.getByRole('row', { name: /^100%/ })).toContainText('370 lb')

  await page.getByLabel('Reps', { exact: true }).fill('40')
  await expect(card.getByRole('alert')).toContainText('Reps must be 1 to 30')
})

test('tool inputs open the numeric keypad and are easy to tap', async ({ page }) => {
  await page.goto('/tools')

  for (const label of ['Total weight', 'Bar weight', 'Weight lifted']) {
    const input = page.getByLabel(label)
    await expect(input).toHaveAttribute('inputmode', 'decimal')
    const box = await input.boundingBox()
    expect(box?.height).toBeGreaterThanOrEqual(44)
  }
  await expect(page.getByLabel('Reps', { exact: true })).toHaveAttribute('inputmode', 'numeric')
})

test('Tools works in dark mode', async ({ page }) => {
  await page.emulateMedia({ colorScheme: 'dark' })
  await page.goto('/tools')

  await expect(page.locator('html')).toHaveClass(/dark/)
  await expect(page.getByRole('region', { name: 'Plate calculator' })).toBeVisible()
})
