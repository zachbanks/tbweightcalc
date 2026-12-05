"""AUTH_MODE: single local user, or Tailscale identity headers from a trusted proxy (#23)."""

from __future__ import annotations

from collections.abc import Generator, Iterator
from contextlib import contextmanager

import pytest
from conftest import AppFactory
from starlette.testclient import TestClient

ME = "/api/v1/me"
BLOCKS = "/api/v1/blocks"
HEALTH = "/api/v1/health"
TRUSTED_PEER = ("127.0.0.1", 50000)
UNTRUSTED_PEER = ("100.64.0.9", 50000)
BLOCK = {"lifts": [{"exercise": "squat", "one_rm": 300}]}


def _identity(login: str, name: str = "") -> dict[str, str]:
    headers = {"Tailscale-User-Login": login, "Tailscale-User-Profile-Pic": "https://example.com/me.png"}
    if name:
        headers["Tailscale-User-Name"] = name
    return headers


@contextmanager
def _client(make_app: AppFactory, peer: tuple[str, int] = TRUSTED_PEER, **kwargs: object) -> Generator[TestClient]:
    test_client = TestClient(make_app(**kwargs), client=peer)
    with test_client:
        yield test_client


@pytest.fixture
def tailscale(make_app: AppFactory) -> Iterator[TestClient]:
    with _client(make_app, auth_mode="tailscale") as test_client:
        yield test_client


def test_single_mode_is_the_local_user(client: TestClient) -> None:
    assert client.get(ME).json() == {"login": "local", "display_name": "Me", "auth_mode": "single"}


def test_single_mode_ignores_identity_headers(make_app: AppFactory) -> None:
    with _client(make_app, auth_mode="single") as client:
        created = client.post(BLOCKS, json=BLOCK, headers=_identity("alice@example.com", "Alice")).json()

        assert client.get(ME, headers=_identity("alice@example.com")).json()["login"] == "local"
        assert client.get(f"{BLOCKS}/{created['id']}", headers=_identity("bob@example.com")).status_code == 200


def test_tailscale_trusted_peer_signs_in_and_creates_the_user(tailscale: TestClient) -> None:
    response = tailscale.get(ME, headers=_identity("alice@example.com", "Alice Smith"))

    assert response.status_code == 200
    assert response.json() == {"login": "alice@example.com", "display_name": "Alice Smith", "auth_mode": "tailscale"}


def test_tailscale_display_name_defaults_to_the_login(tailscale: TestClient) -> None:
    assert tailscale.get(ME, headers=_identity("alice@example.com")).json()["display_name"] == "alice@example.com"


def test_tailscale_updates_a_changed_display_name(tailscale: TestClient) -> None:
    tailscale.get(ME, headers=_identity("alice@example.com", "Alice"))

    assert tailscale.get(ME, headers=_identity("alice@example.com", "Alice B")).json()["display_name"] == "Alice B"
    assert tailscale.get(ME, headers=_identity("alice@example.com")).json()["display_name"] == "Alice B"


def test_tailscale_rejects_spoofed_headers_from_an_untrusted_peer(make_app: AppFactory) -> None:
    with _client(make_app, peer=UNTRUSTED_PEER, auth_mode="tailscale") as client:
        spoofed = {**_identity("alice@example.com", "Alice"), "X-Forwarded-For": "127.0.0.1"}

        me = client.get(ME, headers=spoofed)
        blocks = client.get(BLOCKS, headers=spoofed)

    assert me.status_code == 401
    assert "trusted proxy" in me.json()["detail"]
    assert blocks.status_code == 401


def test_tailscale_rejects_a_trusted_peer_without_the_login_header(tailscale: TestClient) -> None:
    response = tailscale.get(BLOCKS)

    assert response.status_code == 401
    assert "Tailscale-User-Login" in response.json()["detail"]


def test_tailscale_trusts_a_configured_cidr(make_app: AppFactory) -> None:
    with _client(make_app, peer=UNTRUSTED_PEER, auth_mode="tailscale", trusted_proxies="100.64.0.0/10") as client:
        assert client.get(ME, headers=_identity("alice@example.com")).status_code == 200


def test_tailscale_reads_trusted_proxies_from_the_environment(
    make_app: AppFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("AUTH_MODE", "tailscale")
    monkeypatch.setenv("TRUSTED_PROXIES", "10.0.0.5, 100.64.0.9")

    with _client(make_app, peer=UNTRUSTED_PEER) as client:
        assert client.get(ME, headers=_identity("alice@example.com")).json()["auth_mode"] == "tailscale"
    with _client(make_app) as client:
        assert client.get(ME, headers=_identity("alice@example.com")).status_code == 401


def test_health_is_open_in_tailscale_mode(make_app: AppFactory) -> None:
    with _client(make_app, peer=UNTRUSTED_PEER, auth_mode="tailscale") as client:
        assert client.get(HEALTH).status_code == 200


def test_tailscale_users_see_only_their_own_blocks(tailscale: TestClient) -> None:
    alice, bob = _identity("alice@example.com"), _identity("bob@example.com")
    created = tailscale.post(BLOCKS, json=BLOCK, headers=alice)
    assert created.status_code == 201
    block_id = created.json()["id"]

    assert tailscale.get(BLOCKS, headers=bob).json() == []
    assert tailscale.get(f"{BLOCKS}/{block_id}", headers=bob).status_code == 404
    assert tailscale.delete(f"{BLOCKS}/{block_id}", headers=bob).status_code == 404
    assert [b["id"] for b in tailscale.get(BLOCKS, headers=alice).json()] == [block_id]


@pytest.mark.parametrize("bad", ["10.0.0.0/33", "not-an-ip", "127.0.0.1, 10.0.0.0/40", "10.0.0.1/8"])
def test_bad_trusted_proxies_fail_at_startup(make_app: AppFactory, bad: str) -> None:
    with pytest.raises(ValueError, match="TRUSTED_PROXIES"):
        make_app(auth_mode="tailscale", trusted_proxies=bad)


def test_unknown_auth_mode_still_raises(make_app: AppFactory) -> None:
    with pytest.raises(ValueError, match="AUTH_MODE"):
        make_app(auth_mode="local")
