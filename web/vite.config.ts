import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { fileURLToPath } from 'node:url'
import { defineConfig } from 'vite'
import { VitePWA } from 'vite-plugin-pwa'

const API_URL = process.env.TBCALC_API_URL ?? 'http://127.0.0.1:8000'

export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
    // Production builds only: the dev server never registers a service worker.
    VitePWA({
      registerType: 'autoUpdate',
      includeAssets: ['favicon.svg', 'apple-touch-icon.png'],
      manifest: {
        name: 'TB Weight Calc',
        short_name: 'TB Calc',
        description: 'Tactical Barbell Max Strength calculator (unofficial)',
        start_url: '/',
        scope: '/',
        display: 'standalone',
        background_color: '#0a0a0a',
        theme_color: '#0a0a0a',
        icons: [
          { src: 'pwa-192x192.png', sizes: '192x192', type: 'image/png' },
          { src: 'pwa-512x512.png', sizes: '512x512', type: 'image/png' },
          { src: 'maskable-512x512.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' },
        ],
      },
      workbox: {
        globPatterns: ['**/*.{js,css,html,svg,png,woff2}'],
        // The app only shows Latin text: skip the other JetBrains Mono subsets.
        globIgnores: ['**/jetbrains-mono-{cyrillic,cyrillic-ext,greek,vietnamese}-*.woff2'],
        navigateFallback: '/index.html',
        navigateFallbackDenylist: [/^\/api\//],
        clientsClaim: true,
        skipWaiting: true,
        runtimeCaching: [
          {
            // GET reads the app needs offline: saved Blocks and their PDF exports, settings, bars, lifts, about.
            // Not the regenerate preview: it is computed live and must never come from a stale cache.
            // Workbox copies this function into the service worker, so it must not use outside variables.
            urlPattern: ({ url, sameOrigin }) =>
              sameOrigin &&
              /^\/api\/v1\/(blocks|settings|bars|lifts|exercises|lift-presets|about|me)(\/|$)/.test(url.pathname) &&
              !/^\/api\/v1\/blocks\/[^/]+\/regenerate\/?$/.test(url.pathname),
            method: 'GET',
            handler: 'NetworkFirst',
            options: {
              // Holds the signed-in user's data; the app purges it when a different login signs in.
              cacheName: 'api-reads',
              networkTimeoutSeconds: 10,
              cacheableResponse: { statuses: [200] },
              expiration: { maxEntries: 200, maxAgeSeconds: 30 * 24 * 60 * 60 },
            },
          },
        ],
      },
    }),
  ],
  resolve: {
    alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) },
  },
  server: {
    host: true,
    proxy: { '/api': API_URL },
  },
})
