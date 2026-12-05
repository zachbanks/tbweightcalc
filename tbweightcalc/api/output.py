"""Program output in the format the caller asks for: JSON, plain text, Markdown or PDF."""

from __future__ import annotations

import re
from typing import Any, Literal

from fastapi import Response

from ..config import FormattingConfig
from ..core import Program, render

OutputFormat = Literal["json", "text", "markdown", "pdf"]

MEDIA_TYPES = {
    "text": "text/plain; charset=utf-8",
    "markdown": "text/markdown; charset=utf-8",
    "pdf": "application/pdf",
}
EXTENSIONS = {"text": "txt", "markdown": "md", "pdf": "pdf"}

FILE_RESPONSES: dict[int | str, dict[str, Any]] = {
    200: {
        "description": "The program as JSON (default), or as a file for format=text, markdown or pdf",
        "content": {
            "text/plain": {"schema": {"type": "string"}},
            "text/markdown": {"schema": {"type": "string"}},
            "application/pdf": {"schema": {"type": "string", "format": "binary"}},
        },
    }
}


def file_response(
    program: Program,
    title: str | None,
    fmt: Literal["text", "markdown", "pdf"],
    formatting: FormattingConfig | None = None,
) -> Response:
    """The program as a downloadable file named after the title, in the user's weight format."""
    body = render(program, "plain" if fmt == "text" else fmt, formatting=formatting, title=title)
    filename = f"{slugify(title or 'tactical-barbell-max-strength')}.{EXTENSIONS[fmt]}"
    return Response(
        content=body,
        media_type=MEDIA_TYPES[fmt],
        headers={"Content-Disposition": f'inline; filename="{filename}"'},
    )


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "program"
