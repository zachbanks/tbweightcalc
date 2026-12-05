"""What this app is: version and links (#20)."""

from __future__ import annotations

from importlib.metadata import version

from fastapi import APIRouter
from pydantic import BaseModel

REPOSITORY_URL = "https://github.com/zachbanks/tbweightcalc"
OFFICIAL_URL = "https://www.tacticalbarbell.com"

router = APIRouter(tags=["about"])


class AboutOut(BaseModel):
    version: str
    repository_url: str
    official_url: str


@router.get("/about", operation_id="getAbout")
def about() -> AboutOut:
    return AboutOut(version=version("tbweightcalc"), repository_url=REPOSITORY_URL, official_url=OFFICIAL_URL)
