import { ExternalLink } from 'lucide-react'

import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'

import { useAbout } from './queries'

/** App version, links and the unofficial disclaimer. */
export function AboutCard() {
  const about = useAbout()

  return (
    <Card role="region" aria-label="About">
      <CardHeader>
        <CardTitle>About</CardTitle>
        <CardDescription>TB Weight Calc makes Tactical Barbell Max Strength programs from your 1RMs.</CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-3">
        <p className="text-sm">
          Version <span data-testid="app-version">{about.data?.version ?? '…'}</span>
        </p>
        <p className="rounded-lg border border-amber-500/40 bg-amber-500/10 p-3 text-sm">
          Unofficial: not affiliated with Tactical Barbell.
        </p>
        {about.data && (
          <div className="flex flex-col gap-2 sm:flex-row">
            <ExternalButton href={about.data.repository_url} label="Source on GitHub" />
            <ExternalButton href={about.data.official_url} label="Tactical Barbell (official)" />
          </div>
        )}
      </CardContent>
    </Card>
  )
}

function ExternalButton({ href, label }: { href: string; label: string }) {
  return (
    <Button asChild variant="outline" className="h-11 justify-between gap-2 sm:flex-1">
      <a href={href} target="_blank" rel="noreferrer">
        {label} <ExternalLink />
      </a>
    </Button>
  )
}
