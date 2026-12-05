"""Shared API fixtures: every test app gets its own SQLite file."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from fastapi import FastAPI
from starlette.testclient import TestClient

from tbweightcalc.api import create_app

AppFactory = Callable[..., FastAPI]


@pytest.fixture(autouse=True)
def _no_api_url_from_env(monkeypatch: pytest.MonkeyPatch) -> None:  # pyright: ignore[reportUnusedFunction]
    """Tests never reach a real server through the developer's TBCALC_API_URL."""
    monkeypatch.delenv("TBCALC_API_URL", raising=False)


@pytest.fixture
def make_app(tmp_path: Path) -> AppFactory:
    """Build an app on a temporary database; keyword arguments go to create_app."""

    def factory(**kwargs: object) -> FastAPI:
        kwargs.setdefault("database_path", tmp_path / "test.db")
        return create_app(**kwargs)  # pyright: ignore[reportArgumentType]

    return factory


@pytest.fixture
def client(make_app: AppFactory) -> Iterator[TestClient]:
    test_client = TestClient(make_app())
    with test_client:
        yield test_client
