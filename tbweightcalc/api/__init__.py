"""tbweightcalc HTTP API (FastAPI). Run: ``uvicorn tbweightcalc.api:create_app --factory``."""

from .app import create_app

__all__ = ["create_app"]
