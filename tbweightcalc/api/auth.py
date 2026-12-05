"""Who is calling, selected by AUTH_MODE (ADR 0004).

- ``single``: one local user owns everything; identity headers are ignored.
- ``tailscale``: the user comes from the identity headers ``tailscale serve`` adds. They are
  trusted only when the direct peer (the TCP client, never X-Forwarded-For) is a trusted proxy.
"""

from __future__ import annotations

import ipaddress
from dataclasses import dataclass
from email.header import decode_header, make_header
from typing import Annotated, Literal, Union

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .db import get_session
from .models import User

AuthMode = Literal["single", "tailscale"]
SUPPORTED_AUTH_MODES: tuple[AuthMode, ...] = ("single", "tailscale")
DEFAULT_TRUSTED_PROXIES = "127.0.0.1,::1"
SINGLE_USER_LOGIN = "local"
LOGIN_HEADER = "Tailscale-User-Login"
NAME_HEADER = "Tailscale-User-Name"
MAX_NAME_LENGTH = 200

IPNetwork = Union[ipaddress.IPv4Network, ipaddress.IPv6Network]  # noqa: UP007 (runtime alias, Python 3.10)


@dataclass(frozen=True)
class AuthConfig:
    mode: AuthMode
    trusted_proxies: tuple[IPNetwork, ...]


def parse_auth_mode(value: str) -> AuthMode:
    for mode in SUPPORTED_AUTH_MODES:
        if value == mode:
            return mode
    raise ValueError(f"AUTH_MODE {value!r} is not supported; use one of {SUPPORTED_AUTH_MODES}")


def parse_trusted_proxies(value: str) -> tuple[IPNetwork, ...]:
    """Comma-separated IPs or CIDRs. A bad entry raises ValueError naming it."""
    networks: list[IPNetwork] = []
    for entry in (part.strip() for part in value.split(",")):
        if not entry:
            continue
        try:
            networks.append(ipaddress.ip_network(entry))
        except ValueError as error:
            raise ValueError(f"TRUSTED_PROXIES entry {entry!r} is not an IP address or CIDR: {error}") from error
    return tuple(networks)


def is_trusted_peer(host: str | None, trusted: tuple[IPNetwork, ...]) -> bool:
    if not host:
        return False
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return False
    if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped:
        address = address.ipv4_mapped
    return any(address in network for network in trusted)


def _decode(value: str) -> str:
    """Tailscale sends non-ASCII names RFC 2047 encoded (``=?utf-8?q?...?=``)."""
    try:
        return str(make_header(decode_header(value))).strip()
    except (ValueError, LookupError):
        return value.strip()


def get_or_create_user(session: Session, login: str, display_name: str = "") -> User:
    """Find the user by login, creating them on first sight; a new non-empty display name replaces the old one."""
    query = select(User).where(User.login == login)
    user = session.scalars(query).first()
    if user is None:
        try:
            user = User(login=login, display_name=display_name or login)
            session.add(user)
            session.commit()
        except IntegrityError:  # a concurrent request created the user first
            session.rollback()
            user = session.scalars(query).one()
    elif display_name and user.display_name != display_name:
        user.display_name = display_name
        session.commit()
    return user


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(status.HTTP_401_UNAUTHORIZED, detail=detail)


def current_user(request: Request, session: Annotated[Session, Depends(get_session)]) -> User:
    config: AuthConfig = request.app.state.auth
    if config.mode == "single":
        return get_or_create_user(session, SINGLE_USER_LOGIN, "Me")

    peer = request.client.host if request.client else None
    if not is_trusted_peer(peer, config.trusted_proxies):
        raise _unauthorized(
            f"Request did not come from a trusted proxy (peer {peer!r}); open the app through tailscale serve"
        )
    login = request.headers.get(LOGIN_HEADER, "").strip()
    if not login:
        raise _unauthorized(f"Missing {LOGIN_HEADER} header; open the app through tailscale serve")
    if len(login) > MAX_NAME_LENGTH:
        raise _unauthorized(f"{LOGIN_HEADER} header is too long")
    name = _decode(request.headers.get(NAME_HEADER, ""))[:MAX_NAME_LENGTH]
    return get_or_create_user(session, login, name)


SessionDep = Annotated[Session, Depends(get_session)]
UserDep = Annotated[User, Depends(current_user)]


class MeOut(BaseModel):
    login: str
    display_name: str
    auth_mode: AuthMode


router = APIRouter(tags=["auth"])


@router.get("/me", operation_id="getMe")
def get_me(request: Request, user: UserDep) -> MeOut:
    config: AuthConfig = request.app.state.auth
    return MeOut(login=user.login, display_name=user.display_name, auth_mode=config.mode)
