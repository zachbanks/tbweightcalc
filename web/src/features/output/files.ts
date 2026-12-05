const FALLBACK_TITLE = 'tactical-barbell-max-strength'

/** Same file name the API gives the PDF. */
export function pdfFilename(title: string | null | undefined): string {
  const source = title ?? FALLBACK_TITLE
  const slug = source
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
  return `${slug || 'program'}.pdf`
}

/** True when the system share sheet can take a PDF file (iOS/Android, some desktops). */
export function canSharePdf(nav: Navigator = navigator): boolean {
  if (typeof nav.canShare !== 'function' || typeof nav.share !== 'function') return false
  const probe = new File([new Uint8Array()], 'program.pdf', { type: 'application/pdf' })
  return nav.canShare({ files: [probe] })
}

/** Save a blob through a temporary link. */
export function downloadBlob(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  link.click()
  setTimeout(() => {
    URL.revokeObjectURL(url)
  }, 1000)
}
