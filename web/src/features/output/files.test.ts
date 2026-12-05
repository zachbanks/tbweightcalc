import { describe, expect, it, vi } from 'vitest'

import { canSharePdf, pdfFilename } from './files'

describe('pdfFilename', () => {
  it('slugs the title', () => {
    expect(pdfFilename('Block 7: Heavy')).toBe('block-7-heavy.pdf')
  })

  it('falls back when there is no title', () => {
    expect(pdfFilename(null)).toBe('tactical-barbell-max-strength.pdf')
    expect(pdfFilename('!!!')).toBe('program.pdf')
  })
})

describe('canSharePdf', () => {
  it('is false without the Web Share API', () => {
    expect(canSharePdf({} as Navigator)).toBe(false)
  })

  it('asks the browser whether it can share a PDF file', () => {
    const canShare = vi.fn(() => true)

    expect(canSharePdf({ canShare, share: vi.fn() } as unknown as Navigator)).toBe(true)
    expect(canShare).toHaveBeenCalledWith({ files: [expect.any(File)] })
  })
})
