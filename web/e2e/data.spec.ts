import { readFile } from 'node:fs/promises'

import { expect, test } from '@playwright/test'

test('export downloads a versioned JSON file', async ({ page }) => {
  await page.goto('/settings')
  const data = page.getByRole('region', { name: 'Data' })

  const download = page.waitForEvent('download')
  await data.getByRole('button', { name: 'Export data' }).click()
  const file = await download

  expect(file.suggestedFilename()).toMatch(/^tbweightcalc-export-\d{4}-\d{2}-\d{2}\.json$/)
  const body = JSON.parse(await readFile(await file.path(), 'utf8')) as { format: string; version: number }
  expect(body).toMatchObject({ format: 'tbweightcalc-export', version: 1 })
})

test('importing a CLI sessions file shows a summary first, then adds the Block once', async ({ page }, info) => {
  const title = `CLI import ${info.project.name} ${String(Date.now())}`
  const sessions = {
    sessions: [{ id: 'x', name: title, created: '2026-02-01', lifts: [{ exercise: 'squat', one_rm: 315 }] }],
    bars: [],
  }
  const upload = { name: 'sessions.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(sessions)) }
  await page.goto('/settings')
  const data = page.getByRole('region', { name: 'Data' })

  await data.getByLabel('Import file').setInputFiles(upload)
  const summary = page.getByRole('region', { name: 'Import summary' })
  await expect(summary).toContainText('CLI sessions file')
  await expect(summary).toContainText('Blocks: 1 new')
  await summary.getByRole('button', { name: 'Import' }).click()
  await expect(page.getByText('Import done')).toBeVisible()
  await expect(summary).toBeHidden()

  await data.getByLabel('Import file').setInputFiles(upload)
  await expect(summary).toContainText('Blocks: 1 already here')
  await expect(summary.getByRole('button', { name: 'Nothing new' })).toBeDisabled()
  await summary.getByRole('button', { name: 'Cancel' }).click()

  await page.goto('/blocks')
  await expect(page.getByText(title)).toHaveCount(1)
})

test('a file that is not an export is refused', async ({ page }) => {
  await page.goto('/settings')
  await page
    .getByRole('region', { name: 'Data' })
    .getByLabel('Import file')
    .setInputFiles({ name: 'x.json', mimeType: 'application/json', buffer: Buffer.from('{"hello": 1}') })

  await expect(page.getByText(/not a tbweightcalc export/)).toBeVisible()
})
