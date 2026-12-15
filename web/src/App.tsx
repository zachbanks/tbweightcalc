import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { ThemeProvider } from 'next-themes'
import type { ReactNode } from 'react'
import { BrowserRouter, Route, Routes, useLocation } from 'react-router'

import { AppShell } from '@/components/app-shell'
import { ErrorBoundary } from '@/components/error-boundary'
import { Toaster } from '@/components/ui/sonner'
import { BarsScreen } from '@/features/bars/bars-screen'
import { CustomLiftsScreen } from '@/features/custom-lifts/custom-lifts-screen'
import { BodyweightScreen } from '@/features/bodyweight/bodyweight-screen'
import { BlockDetailScreen } from '@/features/blocks/block-detail-screen'
import { BlocksScreen } from '@/features/blocks/blocks-screen'
import { HistoryScreen } from '@/features/history/history-screen'
import { SaveBlockButton } from '@/features/blocks/save-block-button'
import { CompareScreen } from '@/features/compare/compare-screen'
import { CurrentScreen } from '@/features/current/current-screen'
import { NewBlockScreen } from '@/features/new-block/new-block-screen'
import { SettingsScreen } from '@/features/settings/settings-screen'
import { NextBlockScreen } from '@/features/next-block/next-block-screen'
import { ToolsScreen } from '@/features/tools/tools-screen'
import { LogScreen } from '@/features/log/log-screen'
import { NewSessionScreen, SessionScreen } from '@/features/log/session-screens'
import { CacheOwnerGuard } from '@/lib/use-cache-owner'

// offlineFirst: queries still fetch offline, so the service worker can answer from its cache.
const queryClient = new QueryClient({ defaultOptions: { queries: { retry: 1, networkMode: 'offlineFirst' } } })

export default function App() {
  return (
    <ThemeProvider attribute="class" defaultTheme="system" enableSystem disableTransitionOnChange>
      <QueryClientProvider client={queryClient}>
        <BrowserRouter>
          <AppShell>
            <RouteErrorBoundary>
              <Routes>
                <Route path="/" element={<CurrentScreen />} />
                <Route
                  path="/new"
                  element={<NewBlockScreen actions={({ request }) => <SaveBlockButton request={request} />} />}
                />
                <Route path="/blocks" element={<BlocksScreen />} />
                <Route path="/blocks/:blockId" element={<BlockDetailScreen />} />
                <Route path="/blocks/:blockId/next" element={<NextBlockScreen />} />
                <Route path="/blocks/compare" element={<CompareScreen />} />
                <Route path="/bars" element={<BarsScreen />} />
                <Route path="/lifts" element={<CustomLiftsScreen />} />
                <Route path="/bodyweight" element={<BodyweightScreen />} />
                <Route path="/history" element={<HistoryScreen />} />
                <Route path="/log" element={<LogScreen />} />
                <Route path="/log/new" element={<NewSessionScreen />} />
                <Route path="/log/:sessionId" element={<SessionScreen />} />
                <Route path="/tools" element={<ToolsScreen />} />
                <Route path="/settings" element={<SettingsScreen />} />
              </Routes>
            </RouteErrorBoundary>
          </AppShell>
        </BrowserRouter>
        <CacheOwnerGuard />
        <Toaster position="top-center" />
      </QueryClientProvider>
    </ThemeProvider>
  )
}

/** A crash shows a reload message; moving to another screen clears it. */
function RouteErrorBoundary({ children }: { children: ReactNode }) {
  const { pathname } = useLocation()
  return <ErrorBoundary resetKey={pathname}>{children}</ErrorBoundary>
}
