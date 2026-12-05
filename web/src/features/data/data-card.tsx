import { Download, Upload } from 'lucide-react'
import { type ChangeEvent, useRef, useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'

import { api } from '@/api/client'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { downloadBlob } from '@/features/output/files'
import { today } from '@/lib/dates'
import { useOnline } from '@/lib/use-online'

import { exportFilename, hasChanges, type ImportReport, summaryLines } from './summary'

type ImportFile = Record<string, unknown>

async function runImport(body: ImportFile, apply: boolean): Promise<ImportReport> {
  const { data, error } = await api.POST('/api/v1/import', { params: { query: { apply } }, body })
  if (!data) {
    const detail = (error as { detail?: unknown } | undefined)?.detail
    throw new Error(typeof detail === 'string' ? detail : 'Could not read the file')
  }
  return data
}

export function DataCard() {
  const online = useOnline()
  const queryClient = useQueryClient()
  const input = useRef<HTMLInputElement>(null)
  const [pending, setPending] = useState<{ file: ImportFile; report: ImportReport } | null>(null)
  const [busy, setBusy] = useState(false)

  async function exportAll() {
    try {
      const { data } = await api.GET('/api/v1/export')
      if (!data) throw new Error('No data')
      downloadBlob(new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' }), exportFilename(today()))
      toast.success('Data exported')
    } catch {
      toast.error('Could not export your data')
    }
  }

  async function pick(event: ChangeEvent<HTMLInputElement>) {
    const chosen = event.target.files?.[0]
    event.target.value = ''
    if (!chosen) return
    setBusy(true)
    try {
      const file = JSON.parse(await chosen.text()) as ImportFile
      setPending({ file, report: await runImport(file, false) })
    } catch (err) {
      toast.error(err instanceof SyntaxError ? 'That file is not JSON' : (err as Error).message)
    } finally {
      setBusy(false)
    }
  }

  async function apply() {
    if (!pending) return
    setBusy(true)
    try {
      await runImport(pending.file, true)
      await queryClient.invalidateQueries()
      setPending(null)
      toast.success('Import done')
    } catch (err) {
      toast.error((err as Error).message)
    } finally {
      setBusy(false)
    }
  }

  const lines = pending ? summaryLines(pending.report) : []
  const errors = pending?.report.errors ?? []
  const nothingNew = pending !== null && !hasChanges(pending.report)

  return (
    <Card role="region" aria-label="Data">
      <CardHeader>
        <CardTitle>Data</CardTitle>
        <CardDescription>
          Export everything as one JSON file. Import an export or the CLI&apos;s sessions.json; only new items are
          added.
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-3">
        <div className="grid gap-2 sm:grid-cols-2">
          <Button variant="outline" className="h-11" onClick={() => void exportAll()} disabled={!online}>
            <Download /> Export data
          </Button>
          <Button variant="outline" className="h-11" onClick={() => input.current?.click()} disabled={!online || busy}>
            <Upload /> Import file
          </Button>
          <input
            ref={input}
            type="file"
            accept="application/json,.json"
            className="hidden"
            aria-label="Import file"
            onChange={(event) => void pick(event)}
          />
        </div>
        {pending && (
          <section aria-label="Import summary" className="rounded-md border p-3 text-sm">
            <p className="font-medium">
              {pending.report.source === 'cli-sessions' ? 'CLI sessions file' : 'tbweightcalc export'}
            </p>
            <ul className="mt-1 list-disc pl-5">
              {lines.map((line) => (
                <li key={line}>{line}</li>
              ))}
            </ul>
            {errors.length > 0 && (
              <ul className="text-destructive mt-2 list-disc pl-5">
                {errors.map((err, index) => (
                  // Messages can repeat, so the position is the key.
                  <li key={index}>{err}</li>
                ))}
              </ul>
            )}
            <div className="mt-3 grid grid-cols-2 gap-2">
              <Button variant="outline" className="h-11" onClick={() => setPending(null)} disabled={busy}>
                Cancel
              </Button>
              <Button className="h-11" onClick={() => void apply()} disabled={busy || nothingNew || !online}>
                {nothingNew ? 'Nothing new' : 'Import'}
              </Button>
            </div>
          </section>
        )}
      </CardContent>
    </Card>
  )
}
