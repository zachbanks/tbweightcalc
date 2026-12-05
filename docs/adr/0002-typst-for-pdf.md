# Typst for PDF output

The PDF printout is a hard requirement. Today it comes from pandoc + XeLaTeX,
which needs a large TeX install (about 1 GB in a container) and system fonts.
We replace it with Typst through the `typst` PyPI package: self-contained
wheels (about 30 MB) for macOS and Linux, no system dependencies. JetBrains
Mono is bundled (OFL), so the PDF is the same on every machine.

The switch is gated: a Typst proof of concept is printed beside the current
pandoc PDF and the owner approves it on paper (#6). If it fails, pandoc stays,
in the server image only.

## Considered Options

- Keep pandoc + XeLaTeX. Rejected unless the gate fails: image size and
  font setup.
- WeasyPrint (HTML to PDF). Rejected: needs Cairo/Pango system libraries.
  An old unused WeasyPrint path was removed in #7.
- Render the PDF in the browser. Rejected: the CLI needs PDFs offline too,
  and print output would vary by browser.
