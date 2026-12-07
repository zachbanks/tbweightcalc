import { expect, type Page, test } from '@playwright/test'

/** Relative luminance (0 = black, 1 = white) of a computed CSS colour. */
async function luminance(page: Page, selector: string, property: 'backgroundColor' | 'color'): Promise<number> {
  return page
    .locator(selector)
    .first()
    .evaluate((el, prop) => {
      const probe = document.createElement('div')
      probe.style.color = getComputedStyle(el)[prop]
      document.body.append(probe)
      // Chrome may report oklch(); a canvas pixel gives plain sRGB either way.
      const ctx = document.createElement('canvas').getContext('2d')
      if (!ctx) throw new Error('no canvas')
      ctx.fillStyle = getComputedStyle(probe).color
      ctx.fillRect(0, 0, 1, 1)
      probe.remove()
      const [r = 0, g = 0, b = 0] = Array.from(ctx.getImageData(0, 0, 1, 1).data).map((v) => {
        const c = v / 255
        return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4
      })
      return 0.2126 * r + 0.7152 * g + 0.0722 * b
    }, property)
}

const contrast = (a: number, b: number) => (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05)

async function showProgram(page: Page) {
  await page.goto('/new')
  await page.getByLabel('Squat 1RM').fill('405')
  await expect(page.getByTestId('week-1')).toBeVisible()
}

test('each week has a dark header bar in light mode', async ({ page }) => {
  await page.emulateMedia({ colorScheme: 'light' })
  await showProgram(page)
  const header = '[data-testid="week-1"] [data-slot="week-header"]'
  const fill = await luminance(page, header, 'backgroundColor')
  expect(fill).toBeLessThan(0.05) // near black
  expect(contrast(fill, await luminance(page, header, 'color'))).toBeGreaterThan(7)
})

test('the week header stands out from the card in dark mode', async ({ page }) => {
  await page.emulateMedia({ colorScheme: 'dark' })
  await showProgram(page)
  const header = '[data-testid="week-1"] [data-slot="week-header"]'
  const fill = await luminance(page, header, 'backgroundColor')
  const card = await luminance(page, '[data-testid="week-1"]', 'backgroundColor')
  expect(contrast(fill, card)).toBeGreaterThan(3)
  expect(contrast(fill, await luminance(page, header, 'color'))).toBeGreaterThan(7)
})
