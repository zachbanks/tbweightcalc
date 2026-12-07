import { expect, test } from '@playwright/test'

const SETTINGS_URL = '/api/v1/settings'

test('Settings is in the nav and shows About', async ({ page }) => {
  await page.goto('/new')
  await page.getByRole('link', { name: 'Settings' }).first().click()

  await expect(page).toHaveURL(/\/settings$/)
  await expect(page.getByRole('heading', { name: 'Settings', level: 1 })).toBeVisible()
  const about = page.getByRole('region', { name: 'About' })
  await expect(about.getByTestId('app-version')).toHaveText(/^\d+\.\d+/)
  await expect(about).toContainText('Unofficial: not affiliated with Tactical Barbell.')
  await expect(about.getByRole('link', { name: /GitHub/ })).toHaveAttribute(
    'href',
    'https://github.com/zachbanks/tbweightcalc',
  )
  await expect(about.getByRole('link', { name: /Tactical Barbell \(official\)/ })).toBeVisible()

  await page.getByRole('link', { name: 'Manage bars' }).click()
  await expect(page).toHaveURL(/\/bars$/)
})

test('Settings controls are easy to tap and work in dark mode', async ({ page }) => {
  await page.emulateMedia({ colorScheme: 'dark' })
  await page.goto('/settings')

  await expect(page.locator('html')).toHaveClass(/dark/)
  const controls = [
    page.getByRole('radio', { name: 'lbs' }),
    page.getByText('Show decimals (135.0)'),
    page.getByLabel('Bar text'),
    page.getByLabel('Title template'),
    page.getByLabel('Date format'),
    page.getByRole('button', { name: 'Save settings' }),
    page.getByRole('link', { name: 'Manage bars' }),
    page.getByRole('link', { name: /GitHub/ }),
    page.getByRole('link', { name: /Tactical Barbell \(official\)/ }),
  ]
  for (const control of controls) {
    const box = await control.boundingBox()
    expect(box?.height).toBeGreaterThanOrEqual(44)
  }
})

const DEFAULTS = {
  weight_unit: 'lbs',
  show_weight_decimals: false,
  bar_indicator: 'bar',
  title_template: 'Tactical Barbell Max Strength: {date}',
  date_format: '%Y-%m-%d',
}

test('saved settings change the preview and the text output', async ({ page, request }, testInfo) => {
  // All projects share one user, so only one project changes the settings.
  test.skip(testInfo.project.name !== 'phone', 'shared user settings')
  try {
    await page.goto('/settings')
    await page.getByRole('radio', { name: '#' }).click()
    await page.getByLabel('Bar text').fill('barbell')
    await page.getByLabel('Title template').fill('TB Max - {date}')
    await page.getByLabel('Date format').click()
    await page.getByRole('option', { name: 'January 21, 2026' }).click()

    const preview = page.getByRole('region', { name: 'Preview' })
    await expect(preview).toContainText('SQUAT (35# barbell)')
    await expect(preview).toContainText(/TB Max - [A-Z][a-z]+ \d{2}, \d{4}/)

    await page.getByRole('button', { name: 'Save settings' }).click()
    await expect(page.getByText('Settings saved')).toBeVisible()

    const program = await request.post('/api/v1/programs/calculate', {
      data: { lifts: [{ exercise: 'squat', one_rm: 300 }], weeks: [1] },
    })
    expect(((await program.json()) as { text: string }).text).toContain('1RM: 300#')
  } finally {
    await request.put(SETTINGS_URL, { data: DEFAULTS })
  }
})
