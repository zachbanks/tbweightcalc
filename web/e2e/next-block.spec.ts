import { expect, test } from '@playwright/test'

test('start the next Block from a saved one, then compare the two', async ({ page }, testInfo) => {
  const stamp = `${testInfo.project.name} ${String(Date.now())}`
  const first = `Cycle A ${stamp}`
  const second = `Cycle B ${stamp}`
  const created = await page.request.post('/api/v1/blocks', {
    data: {
      title: first,
      start_date: '2026-10-05',
      lifts: [
        { exercise: 'squat', one_rm: 400 },
        { exercise: 'bench press', one_rm: 300 },
      ],
    },
  })
  const { id } = (await created.json()) as { id: number }

  await page.goto(`/blocks/${String(id)}`)
  await page.getByRole('button', { name: 'Next block' }).click()
  const dialog = page.getByRole('dialog')
  await dialog.getByRole('radio', { name: '+5%' }).click()
  await expect(dialog.getByLabel('Bench Press change (%)')).toHaveAttribute('inputmode', 'decimal')
  await dialog.getByRole('button', { name: 'Bench Press change is plus. Make it minus' }).click()
  await dialog.getByLabel('Bench Press change (%)').fill('10')
  await expect(dialog.getByText('300 lb → 270 lb')).toBeVisible()
  await dialog.getByRole('button', { name: 'Review' }).click()

  await expect(page).toHaveURL(new RegExp(`/blocks/${String(id)}/next`))
  await expect(page.getByText('All lifts +5%. Bench Press -10%.')).toBeVisible()
  await expect(page.getByLabel('Squat 1RM')).toHaveValue('420')
  await expect(page.getByLabel('Bench Press 1RM')).toHaveValue('270')

  await page.getByLabel('Custom name').check()
  await page.getByLabel('Name', { exact: true }).fill(second)
  await page.getByRole('button', { name: 'Save Block' }).click()
  await page.getByRole('button', { name: 'Save', exact: true }).click()
  await expect(page.getByRole('heading', { name: second })).toBeVisible()

  await page.getByRole('link', { name: 'Compare' }).click()
  await page.getByRole('combobox', { name: 'From' }).click()
  await page.getByRole('option', { name: new RegExp(first) }).click()
  await expect(page.getByRole('combobox', { name: 'To' })).toContainText(second)

  const changes = page.getByRole('list', { name: '1RM changes' })
  const squat = changes.getByRole('listitem').filter({ hasText: 'Squat' })
  await expect(squat).toContainText('400 lb → 420 lb')
  await expect(squat).toContainText('+20 lb')
  await expect(squat).toContainText('+5%')
  const bench = changes.getByRole('listitem').filter({ hasText: 'Bench Press' })
  await expect(bench).toContainText('-30 lb')
  await expect(bench).toContainText('-10%')
})
