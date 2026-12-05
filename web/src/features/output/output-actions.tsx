import { ClipboardCopy, FileDown, FileText, Share } from 'lucide-react'
import { useState } from 'react'
import { toast } from 'sonner'

import { api } from '@/api/client'
import { Button } from '@/components/ui/button'
import type { CalculateRequest } from '@/features/new-block/request'

import { canSharePdf, downloadBlob, pdfFilename } from './files'

/** Where the PDF comes from: a live calculation or a saved Block's snapshot. */
export type PdfSource = { kind: 'calculate'; request: CalculateRequest } | { kind: 'block'; id: number; title: string }

interface Props {
  source: PdfSource
  text: string
  markdown: string
}

async function fetchPdf(source: PdfSource): Promise<Blob> {
  const result =
    source.kind === 'calculate'
      ? await api.POST('/api/v1/programs/calculate', {
          body: source.request,
          params: { query: { format: 'pdf' } },
          parseAs: 'blob',
        })
      : await api.GET('/api/v1/blocks/{block_id}/export', {
          params: { path: { block_id: source.id }, query: { format: 'pdf' } },
          parseAs: 'blob',
        })
  if (!result.response.ok || !(result.data instanceof Blob)) throw new Error('Could not make the PDF')
  return result.data
}

/** Download PDF, Share, Copy for Notes and Copy Markdown. */
export function OutputActions({ source, text, markdown }: Props) {
  const [busy, setBusy] = useState(false)
  const title = source.kind === 'block' ? source.title : source.request.title
  const filename = pdfFilename(title)
  const shareable = canSharePdf()

  const withPdf = async (run: (pdf: Blob) => Promise<void>) => {
    setBusy(true)
    try {
      await run(await fetchPdf(source))
    } catch (error) {
      if (error instanceof DOMException && error.name === 'AbortError') return
      toast.error(error instanceof Error ? error.message : 'Could not make the PDF')
    } finally {
      setBusy(false)
    }
  }
  const download = () =>
    withPdf(async (pdf) => {
      downloadBlob(pdf, filename)
      toast.success('PDF downloaded')
      return Promise.resolve()
    })
  const share = () =>
    withPdf(async (pdf) => {
      await navigator.share({ files: [new File([pdf], filename, { type: 'application/pdf' })], title: title ?? '' })
    })
  const copy = async (value: string, message: string) => {
    try {
      // navigator.clipboard is undefined outside secure contexts (plain http on the LAN); that TypeError lands here too.
      await navigator.clipboard.writeText(value)
      toast.success(message)
    } catch {
      toast.error('Could not copy. Your browser blocked the clipboard.')
    }
  }

  return (
    <div className="grid grid-cols-2 gap-2 *:w-full [&>*:last-child:nth-child(odd)]:col-span-2 sm:flex sm:flex-wrap sm:*:w-auto">
      {shareable && (
        <Button variant="outline" className="h-11 gap-2" disabled={busy} onClick={() => void share()}>
          <Share /> Share
        </Button>
      )}
      <Button variant="outline" className="h-11 gap-2" disabled={busy} onClick={() => void download()}>
        <FileDown /> Download PDF
      </Button>
      <Button variant="outline" className="h-11 gap-2" onClick={() => void copy(text, 'Copied for Notes')}>
        <ClipboardCopy /> Copy for Notes
      </Button>
      <Button variant="outline" className="h-11 gap-2" onClick={() => void copy(markdown, 'Copied Markdown')}>
        <FileText /> Copy Markdown
      </Button>
    </div>
  )
}
