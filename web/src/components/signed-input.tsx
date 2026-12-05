import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'

interface Props {
  id: string
  /** The number as typed; a leading '-' makes it negative. */
  value: string
  onChange: (value: string) => void
  /** Names the sign button, for example "Change" gives "Change is plus. Make it minus". */
  name: string
  'aria-label'?: string
  placeholder?: string
}

/** A number that can be negative. Phone decimal keypads have no minus key, so the sign is a button. */
export function SignedInput({ id, value, onChange, name, placeholder, ...rest }: Props) {
  const negative = value.startsWith('-')
  const digits = value.replace(/^-/, '')
  return (
    <div className="flex gap-1">
      <Button
        type="button"
        variant="outline"
        className="size-11 shrink-0 text-lg"
        aria-label={negative ? `${name} is minus. Make it plus` : `${name} is plus. Make it minus`}
        onClick={() => onChange(negative ? digits : `-${digits}`)}
      >
        {negative ? '−' : '+'}
      </Button>
      <Input
        id={id}
        aria-label={rest['aria-label']}
        inputMode="decimal"
        autoComplete="off"
        placeholder={placeholder}
        className="h-11 min-w-0 text-lg tabular-nums"
        value={digits}
        onChange={(e) => onChange(negative ? `-${e.target.value}` : e.target.value)}
      />
    </div>
  )
}
