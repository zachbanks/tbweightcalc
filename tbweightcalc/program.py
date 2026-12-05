"""PDF output: convert program Markdown to PDF with pandoc + XeLaTeX."""

from __future__ import annotations

import datetime
import pathlib
import subprocess
import tempfile


def markdown_to_pdf(md_text: str, output_path: str, title: str | None = None):
    """
    Convert markdown to PDF using pandoc + xelatex.

    - Uses a monospace 'coding' font.
    - Uses Pandoc/LaTeX title (big, centered).
    - Adds footer: left = date, right = page number.
    - Expects page breaks as raw '\\pagebreak' (or '\\newpage') in the markdown.
    - Disables the horizontal rule at the top of each page.
    """
    if not title:
        title = f"Tactical Barbell Max Strength: {datetime.date.today():%Y-%m-%d}"

    footer_date = datetime.date.today().strftime("%Y-%m-%d")

    # This markdown is already tailored for PDF by the caller
    md_for_pdf = md_text.lstrip("\n")

    with tempfile.NamedTemporaryFile(delete=False, suffix=".md") as tmp:
        tmp.write(md_for_pdf.encode("utf-8"))
        tmp_path = tmp.name

    title = f"\\Huge\\textbf{{{title}}}"
    cmd = [
        "pandoc",
        "-f",
        "markdown+raw_tex",  # allow \pagebreak / \newpage to pass through
        tmp_path,
        "-o",
        output_path,
        "--pdf-engine=xelatex",
        # Big centered title
        "-V",
        f"title={title}",
        "-V",
        "header-includes=\\usepackage{titling}",
        "-V",
        "header-includes=\\setlength{\\droptitle}{-7em}",
        # Coding-style font + layout
        "-V",
        "mainfont=JetBrainsMono Nerd Font Mono",
        "-V",
        "monofont=JetBrainsMono Nerd Font Mono",
        "-V",
        "fontsize=12pt",
        "-V",
        "geometry:margin=1in",
        # fancyhdr: footer only, no header rule
        "-V",
        "header-includes=\\usepackage{fancyhdr}",
        "-V",
        "header-includes=\\pagestyle{fancy}",
        "-V",
        "header-includes=\\fancyhf{}",  # clear default header/footer
        "-V",
        "header-includes=\\renewcommand{\\headrulewidth}{0pt}",  # ❗ no top line
        # normal pages footer
        "-V",
        f"header-includes=\\fancyfoot[L]{{Generated {footer_date}}}",
        "-V",
        "header-includes=\\fancyfoot[R]{Page \\thepage}",
        # title/plain pages: same footer + no headrule
        "-V",
        (
            "header-includes="
            "\\fancypagestyle{plain}{"
            "\\fancyhf{}"
            "\\renewcommand{\\headrulewidth}{0pt}"
            f"\\fancyfoot[L]{{Generated {footer_date}}}"
            "\\fancyfoot[R]{Page \\thepage}"
            "}"
        ),
    ]

    subprocess.run(cmd, check=True)
    return pathlib.Path(output_path)
