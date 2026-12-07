import { expect, test } from '@playwright/test'

interface Entry {
  id: number
  weight: number
}

test('log, edit and delete a bodyweight entry', async ({ page }, testInfo) => {
  const weight = testInfo.project.name === 'phone' ? '181.5' : '182.5'
  await page.goto('/bodyweight')

  const input = page.getByLabel('Bodyweight (lb)')
  await expect(input).toHaveAttribute('inputmode', 'decimal')
  expect((await input.boundingBox())?.height).toBeGreaterThanOrEqual(44)

  await page.getByLabel('Date').fill('2020-01-02')
  await input.fill(weight)
  await page.getByRole('button', { name: 'Add' }).click()
  const log = page.getByRole('list', { name: 'Bodyweight entries' })
  const row = log.getByRole('listitem').filter({ hasText: `${weight} lb` })
  await expect(row).toContainText('Jan 2, 2020')

  await row.getByRole('button', { name: /^Edit/ }).click()
  await page.getByLabel('Bodyweight (lb)').fill(weight.replace('.5', ''))
  await page.getByRole('button', { name: 'Save' }).click()
  const edited = log.getByRole('listitem').filter({ hasText: `${weight.replace('.5', '')} lb` })
  await expect(edited).toContainText('Jan 2, 2020')

  await edited.getByRole('button', { name: /^Delete/ }).click()
  await page.getByRole('alertdialog').getByRole('button', { name: 'Delete' }).click()
  await expect(edited).toHaveCount(0)
})

test('New Block prefills the pull-up bodyweight with the latest entry', async ({ page }) => {
  await page.goto('/bodyweight')
  await page.getByLabel('Date').fill('2099-12-31')
  await page.getByLabel('Bodyweight (lb)').fill('190')
  await page.getByRole('button', { name: 'Add' }).click()
  await expect(page.getByRole('list', { name: 'Bodyweight entries' })).toContainText('190 lb')

  // Another project may log at the same time, so compare with whatever is latest now.
  await expect(async () => {
    const entries = (await (await page.request.get('/api/v1/bodyweight')).json()) as Entry[]
    await page.goto('/new')
    await expect(page.getByLabel('Bodyweight', { exact: true })).toHaveValue(String(entries[0]?.weight), {
      timeout: 2000,
    })
  }).toPass()

  await page.goto('/bodyweight')
  await page
    .getByRole('list', { name: 'Bodyweight entries' })
    .getByRole('listitem')
    .filter({ hasText: 'Dec 31, 2099' })
    .first()
    .getByRole('button', { name: /^Delete/ })
    .click()
  await page.getByRole('alertdialog').getByRole('button', { name: 'Delete' }).click()
})

test('the pull-up row links to the bodyweight log', async ({ page }) => {
  await page.goto('/new')
  await page.getByRole('link', { name: 'Bodyweight log' }).click()
  await expect(page).toHaveURL(/\/bodyweight$/)
  await expect(page.getByRole('heading', { name: 'Bodyweight' })).toBeVisible()
})
