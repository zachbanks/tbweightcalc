import { expect, type Page, test } from '@playwright/test'

/** Week Mondays per project, so phone and desktop runs never share a week group. */
const WEEKS = { desktop: ['2026-11-02', '2026-10-05'], phone: ['2026-11-09', '2026-10-12'] } as const

function weeksFor(project: string) {
  return project === 'phone' ? WEEKS.phone : WEEKS.desktop
}

async function saveBlock(page: Page, title: string): Promise<number> {
  const saved = await page.request.post('/api/v1/blocks', {
    data: {
      title,
      start_date: '2026-10-01',
      lifts: [
        { exercise: 'squat', one_rm_input: '400' },
        { exercise: 'weighted pullup', one_rm_input: '45', body_weight: 200 },
      ],
    },
  })
  expect(saved.status()).toBe(201)
  return ((await saved.json()) as { id: number }).id
}

/** Other tests save Blocks in parallel, so point the Current Block at ours. */
async function showBlock(page: Page, id: number) {
  await page.route('**/api/v1/blocks/current', async (route) => {
    const response = await route.fetch({
      url: route
        .request()
        .url()
        .replace(/current$/, String(id)),
    })
    await route.fulfill({ response })
  })
}

test.afterEach(async ({ page }) => {
  await page.unrouteAll({ behavior: 'ignoreErrors' })
})

test('log a past Strength Session against the Current Block', async ({ page }, testInfo) => {
  const [monday] = weeksFor(testInfo.project.name)
  const title = `Log ${testInfo.project.name} ${String(Date.now())}`
  await showBlock(page, await saveBlock(page, title))
  // Other tests save Bodyweight entries in parallel, so pin the latest one.
  await page.route('**/api/v1/bodyweight', (route) =>
    route.fulfill({ json: [{ id: 1, measured_on: '2026-10-01', weight: 205 }] }),
  )
  await page.goto('/log')

  await page.getByRole('button', { name: 'Add Session' }).click()
  await page.getByRole('menuitem', { name: 'Log Past Session' }).click()

  await expect(page.getByRole('heading', { name: 'Log Past Session' })).toBeVisible()
  await expect(page.getByLabel('Block')).toContainText(title)
  await expect(page.getByLabel('Week', { exact: true })).toContainText('Week 1')
  await page.getByLabel('Date').fill(monday)
  await page.getByLabel('Start Time').fill('06:00')
  await page.getByLabel('Duration (min)').fill('50')
  for (const n of [1, 2]) await page.getByRole('checkbox', { name: `Squat set ${String(n)}` }).check()
  await expect(page.getByTestId('lift-squat')).not.toContainText('Met')
  await page.getByRole('checkbox', { name: 'Squat set 3' }).check()
  await expect(page.getByTestId('lift-squat')).toContainText('Met')
  await expect(page.getByLabel('Weighted Pull-up bodyweight')).toHaveValue('205')
  await page.getByLabel('Skip Weighted Pull-up').check()
  await page.getByLabel('Notes', { exact: true }).fill(`Heavy day ${title}`)
  await page.getByRole('button', { name: 'Save Session' }).click()

  await expect(page).toHaveURL(/\/log$/)
  const row = page.getByRole('link', { name: new RegExp(`Heavy day ${title}`) })
  await expect(row).toContainText('Strength')
  await expect(row).toContainText('50 min')
  const group = page.getByTestId(`week-${monday}`)
  await expect(group).toContainText('1 Strength')
})

test('filter, view, edit and delete Sessions in the Log', async ({ page }, testInfo) => {
  const [, monday] = weeksFor(testInfo.project.name)
  const tag = `${testInfo.project.name} ${String(Date.now())}`
  const put = (kind: string, startedAt: string, notes: string, extra: object = {}) =>
    page.request.put(`/api/v1/sessions/${crypto.randomUUID()}`, {
      data: {
        kind,
        started_at: startedAt,
        duration_minutes: 40,
        notes,
        updated_at: new Date().toISOString(),
        ...extra,
      },
    })
  const lift = { exercise: 'squat', set_rep: '(3-5) x 5', weight: 300, sets_min: 3, sets_max: 5, sets_done: 3 }
  await put('strength', `${monday}T07:00:00`, `Squats ${tag}`, { week: 1, snapshot: { lifts: [lift] } })
  await put('lss', `${monday}T18:00:00`, `Easy run ${tag}`)

  await page.goto('/log')
  const group = page.getByTestId(`week-${monday}`)
  await expect(group).toContainText('1 Strength · 1 LSS')

  await page.getByRole('radio', { name: 'LSS' }).click()
  await expect(page.getByRole('link', { name: new RegExp(`Easy run ${tag}`) })).toBeVisible()
  await expect(page.getByRole('link', { name: new RegExp(`Squats ${tag}`) })).toHaveCount(0)
  await page.getByRole('radio', { name: 'All' }).click()

  await page.getByRole('link', { name: new RegExp(`Squats ${tag}`) }).click()
  await expect(page.getByRole('heading', { name: 'Strength Session' })).toBeVisible()
  await expect(page.getByRole('checkbox', { name: 'Squat set 3' })).toBeChecked()
  await page.getByLabel('Notes', { exact: true }).fill(`Squats edited ${tag}`)
  await page.getByRole('button', { name: 'Save Session' }).click()
  await expect(page.getByRole('link', { name: new RegExp(`Squats edited ${tag}`) })).toBeVisible()

  await page.getByRole('link', { name: new RegExp(`Squats edited ${tag}`) }).click()
  await page.getByRole('button', { name: 'Delete Session' }).click()
  await page.getByRole('alertdialog').getByRole('button', { name: 'Delete' }).click()
  await expect(page).toHaveURL(/\/log$/)
  await expect(page.getByRole('link', { name: new RegExp(`Squats edited ${tag}`) })).toHaveCount(0)
  await expect(group).toContainText('1 LSS')
  await expect(group).not.toContainText('Strength')
})

test('on the phone, Log takes the Tools tab and Tools moves to Settings and the Current view', async ({
  page,
}, testInfo) => {
  test.skip(testInfo.project.name !== 'phone', 'the tab bar is phone only')
  await page.goto('/')
  const tabs = page.getByRole('navigation', { name: 'Main' }).last()
  await expect(tabs.getByRole('link', { name: 'Log' })).toBeVisible()
  await expect(tabs.getByRole('link', { name: 'Tools' })).toHaveCount(0)
  await expect(page.getByRole('main').getByRole('link', { name: 'Tools' })).toBeVisible()

  await page.goto('/settings')
  await page.getByRole('link', { name: 'Tools' }).click()
  await expect(page).toHaveURL(/\/tools$/)
})

test('the desktop sidebar shows Log and Tools', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== 'desktop', 'the sidebar is desktop only')
  await page.goto('/')
  const sidebar = page.locator('aside').getByRole('navigation', { name: 'Main' })
  await expect(sidebar.getByRole('link', { name: 'Log' })).toBeVisible()
  await expect(sidebar.getByRole('link', { name: 'Tools' })).toBeVisible()
})
