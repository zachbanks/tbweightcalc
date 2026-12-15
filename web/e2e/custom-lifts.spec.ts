import { expect, test } from '@playwright/test'

test('add a lift and a preset, then save a Block with them', async ({ page }, testInfo) => {
  const project = testInfo.project.name
  const press = `Pin Press ${project}`
  const dip = `Weighted Dip ${project}`
  const preset = `Dip Day ${project}`
  const title = `Dip Block ${project} ${String(Date.now())}`

  await page.goto('/settings')
  await page.getByRole('link', { name: 'Manage lifts & presets' }).click()
  await expect(page.getByRole('heading', { name: 'Lifts & presets' })).toBeVisible()

  await page.getByLabel('Lift name').fill(press)
  await page.getByRole('button', { name: 'Add lift' }).click()
  await expect(page.getByRole('list', { name: 'Your lifts' })).toContainText(press)
  // The list can already hold press from an earlier run, so wait for the save to reset the form.
  await expect(page.getByLabel('Lift name')).toHaveValue('')
  await page.getByLabel('Lift name').fill(dip)
  await page.getByRole('radio', { name: 'Bodyweight' }).click()
  await page.getByRole('button', { name: 'Add lift' }).click()
  await expect(page.getByRole('list', { name: 'Your lifts' })).toContainText(dip)

  await page.getByLabel('Preset name').fill(preset)
  for (const lift of [dip, press]) {
    await page.getByRole('combobox', { name: 'Add a lift to the preset' }).click()
    await page.getByRole('option', { name: lift, exact: true }).click()
  }
  await page.getByRole('button', { name: `Move ${press} up` }).click()
  const box = await page.getByRole('button', { name: `Move ${press} down` }).boundingBox()
  expect(box?.height).toBeGreaterThanOrEqual(44)
  await page.getByRole('button', { name: 'Add preset' }).click()
  await expect(page.getByRole('list', { name: 'Your presets' })).toContainText(`${press}, ${dip}`)

  await page.goto('/new')
  await page.getByRole('radio', { name: preset }).click()
  await page.getByLabel(`${press} 1RM`).fill('200')
  await page.getByLabel(`${dip} added weight`).fill('45')
  await page.getByRole('group', { name: dip }).getByLabel('Bodyweight').fill('200')
  const week1 = page.getByTestId('week-1')
  await expect(week1.getByRole('region', { name: press })).toContainText('200 lb')
  await expect(week1.getByRole('region', { name: dip })).toBeVisible()

  await page.getByLabel('Custom name').check()
  await page.getByLabel('Name', { exact: true }).fill(title)
  await page.getByRole('button', { name: 'Save Block' }).click()
  await page.getByRole('button', { name: 'Save', exact: true }).click()
  await expect(page.getByRole('heading', { name: title })).toBeVisible()
  const blockUrl = page.url()

  // Deleting the preset and lifts leaves the saved Block as it was.
  await page.goto('/lifts')
  for (const name of [preset, press, dip]) {
    await page.getByRole('button', { name: `Delete ${name}` }).click()
    await page.getByRole('alertdialog').getByRole('button', { name: 'Delete' }).click()
  }
  await expect(page.getByRole('list', { name: 'Your lifts' })).not.toContainText(press)
  await expect(page.getByRole('list', { name: 'Your presets' })).not.toContainText(preset)

  await page.goto(blockUrl)
  await expect(page.getByTestId('week-1').getByRole('region', { name: press })).toContainText('200 lb')
  await page.getByRole('button', { name: 'Delete' }).click()
  await page.getByRole('alertdialog').getByRole('button', { name: 'Delete' }).click()
  await expect(page).toHaveURL(/\/blocks$/)
})
