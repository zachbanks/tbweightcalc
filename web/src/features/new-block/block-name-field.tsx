import { Checkbox } from '@/components/ui/checkbox'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { useNextTitle } from '@/features/blocks/queries'
import { today } from '@/lib/dates'

interface Props {
  title: string
  customName: boolean
  onChange: (change: { title?: string; customName?: boolean }) => void
}

/** The Block name: the generated one (Settings → title template), or a typed one with Custom name checked. */
export function BlockNameField({ title, customName, onChange }: Props) {
  const generated = useNextTitle(today())

  return (
    <div className="flex flex-col gap-2">
      <Label htmlFor="title">Name</Label>
      <Input
        id="title"
        value={customName ? title : (generated.data ?? '')}
        readOnly={!customName}
        onChange={(e) => {
          onChange({ title: e.target.value })
        }}
        placeholder={customName ? 'Block name' : ''}
        className="h-11 read-only:text-muted-foreground"
      />
      <label className="flex h-11 items-center gap-2 text-sm">
        <Checkbox
          checked={customName}
          onCheckedChange={(on) => {
            onChange({ customName: on === true })
          }}
        />
        Custom name
      </label>
    </div>
  )
}
