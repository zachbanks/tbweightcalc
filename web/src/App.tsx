import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { ThemeProvider } from 'next-themes'

import { AppShell } from '@/components/app-shell'
import { Toaster } from '@/components/ui/sonner'
import { NewBlockScreen } from '@/features/new-block/new-block-screen'

const queryClient = new QueryClient({ defaultOptions: { queries: { retry: 1 } } })

export default function App() {
  return (
    <ThemeProvider attribute="class" defaultTheme="system" enableSystem disableTransitionOnChange>
      <QueryClientProvider client={queryClient}>
        <AppShell>
          <NewBlockScreen />
        </AppShell>
        <Toaster position="top-center" />
      </QueryClientProvider>
    </ThemeProvider>
  )
}
