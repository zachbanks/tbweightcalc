import { expect, type Page, test } from '@playwright/test'

async function waitForServiceWorker(page: Page) {
  await page.goto('/')
  await page.evaluate(async () => {
    await navigator.serviceWorker.ready
  })
  // A page loaded before the worker took control is not controlled until a reload.
  await page.reload()
  await expect.poll(() => page.evaluate(() => navigator.serviceWorker.controller !== null)).toBe(true)
}

test('the app is installable: manifest, icons and a service worker', async ({ page, request }) => {
  await waitForServiceWorker(page)

  const href = await page.locator('link[rel="manifest"]').getAttribute('href')
  expect(href).toBeTruthy()
  const manifest = (await (await request.get(href ?? '')).json()) as {
    name: string
    display: string
    icons: { src: string; sizes: string; purpose?: string }[]
  }
  expect(manifest.name).toBe('TB Weight Calc')
  expect(manifest.display).toBe('standalone')
  expect(manifest.icons.map((i) => i.sizes)).toEqual(expect.arrayContaining(['192x192', '512x512']))
  expect(manifest.icons.some((i) => i.purpose === 'maskable')).toBe(true)
  for (const icon of manifest.icons) {
    expect((await request.get(`/${icon.src}`)).headers()['content-type']).toBe('image/png')
  }
  await expect(page.locator('link[rel="apple-touch-icon"]')).toHaveAttribute('href', '/apple-touch-icon.png')
})

test('a saved Block and its PDF open offline, and writes are off', async ({ page, context, request }, testInfo) => {
  const title = `Offline Block ${testInfo.project.name}`
  const created = await request.post('/api/v1/blocks', {
    data: { title, lifts: [{ exercise: 'squat', one_rm: 455 }] },
  })
  const { id } = (await created.json()) as { id: number }
  const exportUrl = `/api/v1/blocks/${String(id)}/export?format=pdf`

  await waitForServiceWorker(page)
  // Open the list and the Block once online, as a user does, so the service worker caches them.
  await page.goto('/blocks')
  await expect(page.getByRole('link', { name: new RegExp(title) })).toBeVisible()
  await page.getByRole('link', { name: new RegExp(title) }).click()
  await expect(page.getByRole('heading', { name: title })).toBeVisible()
  await expect(page.getByTestId('week-6')).toBeVisible()
  // Fetch the PDF once online, as Download PDF does, so it is cached.
  expect(await page.evaluate(async (url) => (await fetch(url)).status, exportUrl)).toBe(200)

  await context.setOffline(true)
  await page.reload()

  await expect(page.getByRole('heading', { name: title })).toBeVisible()
  await expect(page.getByTestId('week-6')).toBeVisible()
  await expect(page.getByRole('status').filter({ hasText: 'You are offline' })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Delete' })).toBeDisabled()
  await expect(page.getByRole('button', { name: 'Regenerate' })).toBeDisabled()
  const pdf = await page.evaluate(async (url) => {
    const response = await fetch(url)
    return { status: response.status, type: response.headers.get('content-type') }
  }, exportUrl)
  expect(pdf).toEqual({ status: 200, type: 'application/pdf' })
  // The network really is gone: a new calculation fails.
  const calculated = await page.evaluate(() =>
    fetch('/api/v1/programs/calculate', { method: 'POST' }).then(
      () => 'sent',
      () => 'failed',
    ),
  )
  expect(calculated).toBe('failed')

  await page.getByRole('link', { name: 'Blocks' }).first().click()
  await expect(page.getByRole('link', { name: new RegExp(title) })).toBeVisible()

  await context.setOffline(false)
  await expect(page.getByRole('status').filter({ hasText: 'You are offline' })).toHaveCount(0)
})

test('the Current view opens offline and keeps a week change for later', async ({
  page,
  context,
  request,
}, testInfo) => {
  const created = await request.post('/api/v1/blocks', {
    data: { title: `Gym ${testInfo.project.name}`, lifts: [{ exercise: 'squat', one_rm: 455 }] },
  })
  const { id } = (await created.json()) as { id: number }
  const storedWeek = async () =>
    ((await (await request.get(`/api/v1/blocks/${String(id)}`)).json()) as { current_week: number | null }).current_week

  await waitForServiceWorker(page)
  // After the save, the app reads the Current Block again; that read refreshes the offline cache.
  const reread = page.waitForResponse(
    (response) => response.url().endsWith('/api/v1/blocks/current') && response.request().method() === 'GET',
  )
  await page.getByRole('button', { name: 'Next week' }).click()
  await expect(page.getByRole('heading', { name: /Week 2/ })).toBeVisible()
  await expect.poll(storedWeek).toBe(2)
  await reread

  await context.setOffline(true)
  await page.reload()
  await expect(page.getByRole('heading', { name: /Week 2/ })).toBeVisible()
  await page.getByRole('button', { name: 'Next week' }).click()
  await page.reload()
  // The cached Block still says Week 2; the week picked offline wins.
  await expect(page.getByRole('heading', { name: /Week 3/ })).toBeVisible()
  expect(await storedWeek()).toBe(2)

  await context.setOffline(false)
  await expect.poll(storedWeek).toBe(3)
})

test('cached reads are purged when a different login signs in', async ({ page, request }) => {
  const { login } = (await (await request.get('/api/v1/me')).json()) as { login: string }
  const sentinel = '/api/v1/bars/cache-owner-sentinel'
  const plant = () =>
    page.evaluate(async (url) => {
      const cache = await caches.open('api-reads')
      await cache.put(url, new Response('[]'))
    }, sentinel)
  const cached = () =>
    page.evaluate(async (url) => (await caches.open('api-reads').then((c) => c.match(url))) !== undefined, sentinel)
  const owner = () => page.evaluate(() => localStorage.getItem('tbcalc.cache-owner'))

  await waitForServiceWorker(page)
  await expect.poll(owner).toBe(login)

  // Same login: the cache stays.
  await plant()
  await page.reload()
  await expect.poll(owner).toBe(login)
  expect(await cached()).toBe(true)

  // The cache belonged to someone else: it is purged and the new login recorded.
  await page.evaluate(() => localStorage.setItem('tbcalc.cache-owner', 'someone-else'))
  await page.reload()
  await expect.poll(owner).toBe(login)
  await expect.poll(cached).toBe(false)
})
