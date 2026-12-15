import { CalendarCheck, Dumbbell, History, LayoutList, NotebookPen, Settings, Wrench } from 'lucide-react'
import type { ReactNode } from 'react'
import { NavLink } from 'react-router'

import { OfflineBanner } from '@/components/offline-banner'
import { useAbout } from '@/features/settings/queries'
import { cn } from '@/lib/utils'

const LOG = { label: 'Log', icon: NotebookPen, to: '/log', enabled: true } as const
const TOOLS = { label: 'Tools', icon: Wrench, to: '/tools', enabled: true } as const
const SETTINGS = { label: 'Settings', icon: Settings, to: '/settings', enabled: true } as const
const MAIN = [
  { label: 'Current', icon: CalendarCheck, to: '/', enabled: true },
  { label: 'Blocks', icon: LayoutList, to: '/blocks', enabled: true },
  { label: 'History', icon: History, to: '/history', enabled: true },
] as const
/** The sidebar has room for every screen. */
const SIDEBAR = [...MAIN, LOG, TOOLS, SETTINGS]
/** The phone tab bar holds five, so Log takes Tools' place; Tools is linked from Settings and Current. */
const TABS = [...MAIN, LOG, SETTINGS]

/** Mobile-first shell: bottom navigation on phones, sidebar from md up. */
export function AppShell({ children }: { children: ReactNode }) {
  return (
    <div className="min-h-dvh bg-background text-foreground md:grid md:grid-cols-[14rem_1fr]">
      <aside className="hidden border-r bg-sidebar md:flex md:flex-col md:gap-6 md:p-4">
        <Brand />
        <nav aria-label="Main" className="flex flex-col gap-1">
          {SIDEBAR.map((item) => (
            <NavItem key={item.label} {...item} layout="row" />
          ))}
        </nav>
        <SidebarFooter />
      </aside>

      <div className="flex min-h-dvh flex-col">
        <header className="sticky top-0 z-10 flex min-h-14 items-center border-b bg-background/90 px-4 pt-[env(safe-area-inset-top)] backdrop-blur md:hidden">
          <Brand />
        </header>
        <OfflineBanner />
        <main className="flex-1 px-4 pt-4 pb-24 md:p-8">{children}</main>
      </div>

      <nav
        aria-label="Main"
        className="fixed inset-x-0 bottom-0 z-10 grid grid-cols-5 border-t bg-background/95 pb-[env(safe-area-inset-bottom)] backdrop-blur md:hidden"
      >
        {TABS.map((item) => (
          <NavItem key={item.label} {...item} layout="tab" />
        ))}
      </nav>
    </div>
  )
}

/** Disclaimer and app version, small, at the foot of the sidebar. */
function SidebarFooter() {
  const about = useAbout()
  return (
    <footer
      data-testid="app-footer"
      className="mt-auto flex flex-col gap-0.5 text-[0.625rem] leading-tight text-muted-foreground"
    >
      <p>Unofficial. Not affiliated with Tactical Barbell.</p>
      {about.data && <p>v{about.data.version}</p>}
    </footer>
  )
}

function Brand() {
  return (
    <div className="flex items-center gap-2.5">
      <span className="grid size-8 place-items-center rounded-sm bg-primary text-primary-foreground">
        <Dumbbell className="size-4" />
      </span>
      <span className="flex flex-col leading-none">
        <span className="font-heading text-lg font-bold tracking-[0.06em] uppercase">tbweightcalc</span>
        <span className="font-heading text-[0.65rem] font-semibold tracking-[0.16em] text-muted-foreground uppercase">
          Max Strength
        </span>
      </span>
    </div>
  )
}

interface NavItemProps {
  label: string
  icon: typeof CalendarCheck
  to: string
  enabled: boolean
  layout: 'row' | 'tab'
}

function NavItem({ label, icon: Icon, to, enabled, layout }: NavItemProps) {
  const base = cn(
    'relative flex items-center text-muted-foreground transition-colors font-heading font-semibold uppercase',
    layout === 'row'
      ? 'h-11 gap-3 rounded-md px-3 text-sm tracking-[0.06em]'
      : 'h-16 flex-col justify-center gap-1 text-[0.68rem] tracking-[0.08em]',
  )
  if (!enabled) {
    return (
      <span aria-disabled="true" title={`${label} (coming soon)`} className={cn(base, 'opacity-40')}>
        <Icon className="size-5" />
        {label}
      </span>
    )
  }
  return (
    <NavLink
      to={to}
      end={to === '/'}
      className={({ isActive }) =>
        cn(
          base,
          'hover:text-foreground',
          isActive && 'text-foreground',
          isActive && layout === 'row' && 'bg-sidebar-accent',
          // Tab bar: an olive bar across the top of the active tab.
          isActive &&
            layout === 'tab' &&
            'text-primary before:absolute before:inset-x-5 before:top-0 before:h-0.5 before:bg-primary',
        )
      }
    >
      <Icon className="size-5" />
      {label}
    </NavLink>
  )
}
