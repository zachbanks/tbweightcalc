import { CartesianGrid, Line, LineChart, XAxis, YAxis } from 'recharts'

import { type ChartConfig, ChartContainer, ChartTooltip, ChartTooltipContent } from '@/components/ui/chart'
import { formatDate } from '@/lib/dates'
import { formatWeight } from '@/lib/lifts'

import type { ChartPoint } from './entry'

const config = { oneRm: { label: '1RM', color: 'var(--primary)' } } satisfies ChartConfig

/** One lift's 1RM over time. */
export function OneRmChart({ points, label }: { points: ChartPoint[]; label: string }) {
  if (points.length === 0) {
    return <p className="py-10 text-center text-sm text-muted-foreground">No 1RM entries yet. Add one below.</p>
  }
  return (
    <div role="img" aria-label={label}>
      <ChartContainer config={config} className="aspect-auto h-52 w-full">
        <LineChart data={points} margin={{ left: 4, right: 12, top: 8 }}>
          <CartesianGrid vertical={false} />
          <XAxis
            dataKey="date"
            tickLine={false}
            axisLine={false}
            tickMargin={8}
            minTickGap={24}
            tickFormatter={(iso: string) => formatDate(iso).replace(/, \d+$/, '')}
          />
          <YAxis width={40} tickLine={false} axisLine={false} domain={['dataMin - 10', 'dataMax + 10']} />
          <ChartTooltip
            content={
              <ChartTooltipContent
                labelFormatter={(_, payload) => {
                  const point = payload[0]?.payload as ChartPoint | undefined
                  return point ? formatDate(point.date) : ''
                }}
                formatter={(value) => formatWeight(Number(value))}
              />
            }
          />
          <Line
            dataKey="oneRm"
            type="monotone"
            stroke="var(--color-oneRm)"
            strokeWidth={2}
            dot={{ r: 4, fill: 'var(--color-oneRm)' }}
            isAnimationActive={false}
          />
        </LineChart>
      </ChartContainer>
    </div>
  )
}
