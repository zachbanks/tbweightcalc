import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Checkbox } from '@/components/ui/checkbox'
import { Label } from '@/components/ui/label'
import { type DeviceFlag, useDeviceFlag } from '@/lib/device-flags'

/** Settings kept on this device only (localStorage), not in the account. */
export function DeviceCard() {
  return (
    <Card role="region" aria-label="This Device">
      <CardHeader>
        <CardTitle>This Device</CardTitle>
        <CardDescription>Saved on this browser only.</CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-3">
        <FlagCheckbox flag="keepAwake" label="Keep Screen Awake on the Current View" />
        <FlagCheckbox flag="debug" label="Debug Logging (browser console)" />
      </CardContent>
    </Card>
  )
}

function FlagCheckbox({ flag, label }: { flag: DeviceFlag; label: string }) {
  const [on, setOn] = useDeviceFlag(flag)
  return (
    <Label className="flex min-h-11 items-center gap-3 rounded-md border px-3 font-normal">
      <Checkbox checked={on} onCheckedChange={(checked) => setOn(checked === true)} />
      {label}
    </Label>
  )
}
