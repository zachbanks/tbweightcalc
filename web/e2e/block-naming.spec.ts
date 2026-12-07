import { expect, type APIRequestContext, test } from '@playwright/test'

/** The name the server gives an untitled Block starting today (the title template in Settings). */
async function generatedName(request: APIRequestContext): Promise<string> {
  const response = await request.get('/api/v1/blocks/next-title')
  return ((await response.json()) as { title: string }).title
}

test('a new Block gets the generated name unless Custom name is checked', async ({ page }) => {
  await page.goto('/new')
  const name = page.getByLabel('Name', { exact: true })
  await expect(name).toHaveValue(await generatedName(page.request))
  await expect(name).not.toBeEditable()

  await page.getByLabel('Custom name').check()
  await expect(name).toBeEditable()
  await name.fill('Deload week')
  await page.getByLabel('Squat 1RM').fill('400')

  await page.getByRole('button', { name: 'Save Block' }).click()
  await expect(page.getByRole('dialog')).toContainText('Deload week')
  await page.getByRole('button', { name: 'Save', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Deload week' })).toBeVisible()
})

test('an untitled Block is saved with the generated name', async ({ page }) => {
  await page.goto('/new')
  await page.getByLabel('Squat 1RM').fill('400')
  const expected = await generatedName(page.request)

  await page.getByRole('button', { name: 'Save Block' }).click()
  await expect(page.getByRole('dialog')).toContainText(expected)
  await page.getByRole('button', { name: 'Save', exact: true }).click()
  await expect(page.getByRole('heading', { name: expected })).toBeVisible()
})

test('load a prior Block into New Block', async ({ page }, testInfo) => {
  const title = `Prior ${testInfo.project.name} ${String(Date.now())}`
  await page.request.post('/api/v1/blocks', {
    data: {
      title,
      lifts: [
        { exercise: 'squat', one_rm: 405, bar_weight: 25, bar_label: 'Axle Bar' },
        { exercise: 'overhead press', one_rm: 185 },
      ],
      weeks: [3],
    },
  })

  await page.goto('/new')
  await page.getByRole('combobox', { name: 'Load from a Block' }).click()
  await page.getByRole('option', { name: title }).click()

  await expect(page.getByLabel('Squat 1RM')).toHaveValue('405')
  await expect(page.getByLabel('Overhead Press 1RM')).toHaveValue('185')
  await expect(page.getByLabel('Bench Press 1RM')).toHaveCount(0)
  await expect(page.getByRole('radio', { name: 'Week 3' })).toBeChecked()
  await expect(page.getByLabel('Name', { exact: true })).toHaveValue(await generatedName(page.request))
})
