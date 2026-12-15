import { ChevronRight, Save } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router'
import { toast } from 'sonner'

import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Checkbox } from '@/components/ui/checkbox'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import { BodyweightCard } from '@/features/bodyweight/bodyweight-card'
import { DataCard } from '@/features/data/data-card'
import { today } from '@/lib/dates'
import { useOnline } from '@/lib/use-online'

import { AboutCard } from './about-card'
import { DeviceCard } from './device-card'
import {
  DATE_FORMATS,
  type DateFormat,
  formatTitle,
  type OutputSettings,
  previewWeight,
  WEIGHT_UNITS,
  type WeightUnit,
} from './preview'
import { useSaveSettings, useSettings } from './queries'

/** Bodyweight, output settings, links to Bars and to Lifts & presets, and About. */
export function SettingsScreen() {
  const settings = useSettings()

  return (
    <div className="mx-auto flex w-full max-w-2xl flex-col gap-4">
      <h1 className="text-2xl font-semibold tracking-tight">Settings</h1>
      <BodyweightCard />
      {/* Keyed on the fetch time so a refetch (e.g. after an import) resets the form instead of keeping stale values. */}
      {settings.data && <OutputForm key={settings.dataUpdatedAt} initial={settings.data} />}
      {settings.isError && <p role="alert">{settings.error.message}</p>}
      <Card>
        <CardHeader>
          <CardTitle>Tools</CardTitle>
          <CardDescription>Plate math, 1RM and other calculators.</CardDescription>
        </CardHeader>
        <CardContent>
          <Button asChild variant="outline" className="h-11 w-full justify-between">
            <Link to="/tools">
              Tools <ChevronRight />
            </Link>
          </Button>
        </CardContent>
      </Card>
      <Card>
        <CardHeader>
          <CardTitle>Bars</CardTitle>
          <CardDescription>Add named bars, for example an Axle Bar.</CardDescription>
        </CardHeader>
        <CardContent>
          <Button asChild variant="outline" className="h-11 w-full justify-between">
            <Link to="/bars">
              Manage bars <ChevronRight />
            </Link>
          </Button>
        </CardContent>
      </Card>
      <Card>
        <CardHeader>
          <CardTitle>Lifts &amp; presets</CardTitle>
          <CardDescription>Add your own lifts, such as a Pin Press, and Lift presets for New Block.</CardDescription>
        </CardHeader>
        <CardContent>
          <Button asChild variant="outline" className="h-11 w-full justify-between">
            <Link to="/lifts">
              Manage lifts &amp; presets <ChevronRight />
            </Link>
          </Button>
        </CardContent>
      </Card>
      <DataCard />
      <DeviceCard />
      <AboutCard />
    </div>
  )
}

function OutputForm({ initial }: { initial: OutputSettings }) {
  const [draft, setDraft] = useState(initial)
  const save = useSaveSettings()
  const online = useOnline()
  const set = (change: Partial<OutputSettings>) => {
    setDraft((current) => ({ ...current, ...change }))
  }
  const submit = () => {
    save.mutate(draft, {
      onSuccess: () => toast.success('Settings saved'),
      onError: (error) => toast.error(error.message),
    })
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Output</CardTitle>
        <CardDescription>How the text, Markdown and PDF output looks.</CardDescription>
      </CardHeader>
      <CardContent>
        <form
          className="flex flex-col gap-5"
          onSubmit={(e) => {
            e.preventDefault()
            submit()
          }}
        >
          <div className="flex flex-col gap-2">
            <Label id="weight-unit-label">Weight unit</Label>
            <ToggleGroup
              type="single"
              variant="outline"
              value={draft.weight_unit}
              onValueChange={(unit) => {
                if (unit) set({ weight_unit: unit as WeightUnit })
              }}
              aria-labelledby="weight-unit-label"
              className="grid w-full grid-cols-3"
            >
              {WEIGHT_UNITS.map((unit) => (
                <ToggleGroupItem key={unit.value} value={unit.value} className="h-11">
                  {unit.label}
                </ToggleGroupItem>
              ))}
            </ToggleGroup>
          </div>

          <Label className="flex h-11 items-center gap-3 rounded-md border px-3 font-normal">
            <Checkbox
              checked={draft.show_weight_decimals}
              onCheckedChange={(checked) => set({ show_weight_decimals: checked === true })}
            />
            Show decimals (135.0)
          </Label>

          <TextField
            id="bar-indicator"
            label="Bar text"
            help="Shown after a custom bar weight, for example SQUAT (35 lbs bar)."
            value={draft.bar_indicator}
            onChange={(bar_indicator) => set({ bar_indicator })}
          />
          <TextField
            id="title-template"
            label="Title template"
            help="Names a new Block, unless you check Custom name. {date} becomes the date, {year} the year, {n} the Block number (01, 02, …; restarts each year when the template has {year}). Example: TB{year}-{n}."
            value={draft.title_template}
            onChange={(title_template) => set({ title_template })}
          />

          <div className="flex flex-col gap-2">
            <Label htmlFor="date-format">Date format</Label>
            <Select value={draft.date_format} onValueChange={(value) => set({ date_format: value as DateFormat })}>
              <SelectTrigger id="date-format" className="h-11 w-full data-[size=default]:h-11">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {DATE_FORMATS.map((format) => (
                  <SelectItem key={format.value} value={format.value} className="h-11">
                    {format.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <Preview settings={draft} />

          <Button type="submit" className="h-11 gap-2" disabled={save.isPending || !online}>
            <Save /> Save settings
          </Button>
        </form>
      </CardContent>
    </Card>
  )
}

function Preview({ settings }: { settings: OutputSettings }) {
  return (
    <section aria-label="Preview" className="rounded-lg bg-muted p-3 font-mono text-sm">
      <p className="font-semibold">{formatTitle(settings, today())}</p>
      <p>
        SQUAT ({previewWeight(35, settings)} {settings.bar_indicator})
      </p>
      <p>1RM: {previewWeight(315, settings)}</p>
    </section>
  )
}

interface TextFieldProps {
  id: string
  label: string
  help: string
  value: string
  onChange: (value: string) => void
}

function TextField({ id, label, help, value, onChange }: TextFieldProps) {
  return (
    <div className="flex flex-col gap-2">
      <Label htmlFor={id}>{label}</Label>
      <Input
        id={id}
        className="h-11"
        value={value}
        maxLength={id === 'bar-indicator' ? 40 : 120}
        aria-describedby={`${id}-help`}
        onChange={(e) => {
          onChange(e.target.value)
        }}
      />
      <p id={`${id}-help`} className="text-xs text-muted-foreground">
        {help}
      </p>
    </div>
  )
}
