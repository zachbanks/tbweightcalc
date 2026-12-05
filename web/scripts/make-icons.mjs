// Render public/icon.svg to the PNG app icons with Chromium (run: node scripts/make-icons.mjs).
import { readFile } from 'node:fs/promises'

import { chromium } from '@playwright/test'

const svg = await readFile(new URL('../public/icon.svg', import.meta.url), 'utf8')
const icons = [
  ['pwa-192x192.png', 192],
  ['pwa-512x512.png', 512],
  ['maskable-512x512.png', 512],
  ['apple-touch-icon.png', 180],
]

const browser = await chromium.launch()
for (const [name, size] of icons) {
  const page = await browser.newPage({ viewport: { width: size, height: size } })
  const sized = svg.replace('width="512" height="512"', `width="${size}" height="${size}"`)
  await page.setContent(`<body style="margin:0">${sized}</body>`)
  await page.screenshot({ path: new URL(`../public/${name}`, import.meta.url).pathname })
  await page.close()
}
await browser.close()
