# Typst PDF proof of concept (#6)

Throwaway spike. It checks that Typst can replace pandoc + XeLaTeX for the
printout (see docs/adr/0002-typst-for-pdf.md, PR #29).

    PYTHONPATH=. uv run --no-project --with typst --with pyyaml python spikes/typst-poc/render.py

This writes `out/typst.pdf` and `out/pandoc.pdf` for the same program (README
example lifts, all six weeks). Print both and compare.

- `program.typ`: the Typst layout. It reads the program as JSON data, so no
  text needs escaping.
- `fonts/`: JetBrains Mono Regular and Bold, SIL Open Font License (`OFL.txt`).
  Typst uses only these fonts, so the PDF is the same on every machine.
- Typst wheel: about 30 MB, no system dependencies. pandoc + TeX: about 1 GB.

Result on screen: same page size (US Letter), same 6 pages, line positions
within 1-2 px at 80 dpi. The pandoc PDF uses the "JetBrainsMono Nerd Font Mono"
system font; the glyphs are the same design.

#8 turns this into the real PDF step once the owner approves the printout.
