import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { ThemeProvider } from 'next-themes'
import { BrowserRouter, Route, Routes } from 'react-router'

import { AppShell } from '@/components/app-shell'
import { Toaster } from '@/components/ui/sonner'
import { BarsScreen } from '@/features/bars/bars-screen'
import { BodyweightScreen } from '@/features/bodyweight/bodyweight-screen'
import { BlockDetailScreen } from '@/features/blocks/block-detail-screen'
import { BlocksScreen } from '@/features/blocks/blocks-screen'
import { HistoryScreen } from '@/features/history/history-screen'
import { SaveBlockButton } from '@/features/blocks/save-block-button'
import { CompareScreen } from '@/features/compare/compare-screen'
import { NewBlockScreen } from '@/features/new-block/new-block-screen'
import { SettingsScreen } from '@/features/settings/settings-screen'
import { NextBlockScreen } from '@/features/next-block/next-block-screen'
import { ToolsScreen } from '@/features/tools/tools-screen'

// offlineFirst: queries still fetch offline, so the service worker can answer from its cache.
const queryClient = new QueryClient({ defaultOptions: { queries: { retry: 1, networkMode: 'offlineFirst' } } })

export default function App() {
  return (
    <ThemeProvider attribute="class" defaultTheme="system" enableSystem disableTransitionOnChange>
      <QueryClientProvider client={queryClient}>
        <BrowserRouter>
          <AppShell>
            <Routes>
              <Route
                path="/"
                element={<NewBlockScreen actions={({ request }) => <SaveBlockButton request={request} />} />}
              />
              <Route path="/blocks" element={<BlocksScreen />} />
              <Route path="/blocks/:blockId" element={<BlockDetailScreen />} />
              <Route path="/blocks/:blockId/next" element={<NextBlockScreen />} />
              <Route path="/blocks/compare" element={<CompareScreen />} />
              <Route path="/bars" element={<BarsScreen />} />
              <Route path="/bodyweight" element={<BodyweightScreen />} />
              <Route path="/history" element={<HistoryScreen />} />
              <Route path="/tools" element={<ToolsScreen />} />
              <Route path="/settings" element={<SettingsScreen />} />
            </Routes>
          </AppShell>
        </BrowserRouter>
        <Toaster position="top-center" />
      </QueryClientProvider>
    </ThemeProvider>
  )
}
