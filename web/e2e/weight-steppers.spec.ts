import { expect, type Page, test } from '@playwright/test'

const step = (page: Page, direction: 'Increase' | 'Decrease', field: string) =>
  page.getByRole('button', { name: `${direction} ${field} by 5 lb` })

test('tapping + and - steps the 1RM by 5 lb', async ({ page }) => {
  await page.goto('/new')
  const input = page.getByLabel('Squat 1RM')

  // An empty field starts from the example in the placeholder ('e.g. 315').
  await step(page, 'Increase', 'Squat 1RM').click()
  await expect(input).toHaveValue('315')
  await step(page, 'Increase', 'Squat 1RM').click()
  await expect(input).toHaveValue('320')
  await expect(page.getByTestId('week-1').getByRole('region', { name: 'Squat' })).toContainText('320 lb')

  await input.fill('402.5')
  await step(page, 'Decrease', 'Squat 1RM').click()
  await expect(input).toHaveValue('397.5')

  const plus = step(page, 'Increase', 'Squat 1RM')
  const box = await plus.boundingBox()
  expect(box?.height).toBeGreaterThanOrEqual(44)
  expect(box?.width).toBeGreaterThanOrEqual(44)
})

test('an expression turns the steppers off', async ({ page }) => {
  await page.goto('/new')

  await page.getByLabel('Squat 1RM').fill('300 + 5%')

  await expect(step(page, 'Increase', 'Squat 1RM')).toBeDisabled()
  await expect(step(page, 'Decrease', 'Squat 1RM')).toBeDisabled()
  await page.getByLabel('Squat 1RM').fill('300')
  await expect(step(page, 'Increase', 'Squat 1RM')).toBeEnabled()
})

test('holding + repeats', async ({ page }) => {
  await page.goto('/tools')
  const input = page.getByLabel('Total weight')
  await input.fill('225')

  await step(page, 'Increase', 'Total weight').hover()
  await page.mouse.down()
  await expect.poll(async () => Number(await input.inputValue())).toBeGreaterThanOrEqual(245)
  await page.mouse.up()
  const held = await input.inputValue()
  await page.waitForTimeout(300)
  await expect(input).toHaveValue(held)
})

test('the keyboard steps once per press', async ({ page }) => {
  await page.goto('/tools')
  const input = page.getByLabel('Weight lifted')
  await input.fill('315')

  await step(page, 'Increase', 'Weight lifted').focus()
  await page.keyboard.press('Enter')

  await expect(input).toHaveValue('320')
})

test('the plate calculator follows the steppers', async ({ page }) => {
  await page.goto('/tools')
  const card = page.getByRole('region', { name: 'Plate calculator' })
  await page.getByLabel('Total weight').fill('225')
  await expect(card.getByTestId('plate-text')).toHaveText('(45 x 2)')

  await step(page, 'Increase', 'Total weight').click()
  await step(page, 'Increase', 'Total weight').click()

  await expect(card.getByTestId('plate-text')).toHaveText('(45 x 2) 5')
  await step(page, 'Decrease', 'Bar weight').click()
  await expect(page.getByLabel('Bar weight')).toHaveValue('40')
})

test('every weight input has steppers', async ({ page }) => {
  await page.goto('/new')
  await expect(step(page, 'Increase', 'Weighted Pull-up added weight')).toBeVisible()
  await expect(step(page, 'Increase', 'Bodyweight')).toBeVisible()
  await page.getByRole('combobox', { name: 'Squat bar' }).click()
  await page.getByRole('option', { name: 'Other weight' }).click()
  await step(page, 'Decrease', 'Squat bar weight').click()
  await expect(page.getByLabel('Squat bar weight')).toHaveValue('40')
  await expect(step(page, 'Increase', 'Squat reps')).toHaveCount(0)

  await page.goto('/bars')
  await expect(step(page, 'Increase', 'bar weight')).toBeVisible()

  await page.goto('/bodyweight')
  await expect(step(page, 'Increase', 'Bodyweight')).toBeVisible()

  await page.goto('/tools')
  await expect(step(page, 'Increase', 'Reps')).toHaveCount(0)

  await page.goto('/history')
  await page.getByRole('button', { name: 'Add 1RM' }).click()
  const dialog = page.getByRole('dialog')
  await expect(dialog.getByRole('button', { name: 'Increase 1RM by 5 lb' })).toBeVisible()
})

test.describe('at 320 px wide', () => {
  test.use({ viewport: { width: 320, height: 640 } })

  /** No sideways scroll, and no control pushed past the edge of a clipping card. */
  const fits = async (page: Page) => {
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)
    expect(overflow).toBeLessThanOrEqual(0)
    const clipped = await page.evaluate(() =>
      [...document.querySelectorAll<HTMLElement>('input, button, [role=combobox]')]
        .filter((el) => el.offsetParent !== null && el.getBoundingClientRect().right > window.innerWidth)
        .map((el) => el.getAttribute('aria-label') ?? (el.id || el.textContent)),
    )
    expect(clipped).toEqual([])
  }

  test('weight inputs fit without scrolling sideways', async ({ page }) => {
    await page.goto('/new')
    await page.getByRole('combobox', { name: 'Squat bar' }).click()
    await page.getByRole('option', { name: 'Other weight' }).click()
    await expect(page.getByLabel('Squat bar weight')).toBeVisible()
    await fits(page)

    for (const path of ['/tools', '/bars', '/bodyweight']) {
      await page.goto(path)
      await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
      await fits(page)
    }

    await page.goto('/history')
    await page.getByRole('button', { name: 'Add 1RM' }).click()
    const dialog = page.getByRole('dialog')
    await dialog.getByRole('radio', { name: 'Estimated' }).click()
    await expect(dialog.getByRole('button', { name: 'Increase Weight by 5 lb' })).toBeVisible()
    const box = await dialog.boundingBox()
    expect((box?.x ?? 0) + (box?.width ?? 0)).toBeLessThanOrEqual(320)
    await fits(page)
  })
})
