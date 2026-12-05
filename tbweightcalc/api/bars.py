"""Named bars: list, create, update, delete."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import select

from .auth import SessionDep, UserDep
from .models import Bar
from .schemas import BarIn, BarOut

router = APIRouter(prefix="/bars", tags=["bars"])


@router.get("", operation_id="listBars")
def list_bars(session: SessionDep, user: UserDep) -> list[BarOut]:
    bars = session.scalars(select(Bar).where(Bar.user_id == user.id).order_by(Bar.name_key)).all()
    return [bar_out(bar) for bar in bars]


@router.post("", operation_id="createBar", status_code=status.HTTP_201_CREATED)
def create_bar(body: BarIn, session: SessionDep, user: UserDep) -> BarOut:
    _check_unique(session, user.id, body.name)
    bar = Bar(user_id=user.id, name=body.name, name_key=bar_name_key(body.name), weight=body.weight)
    session.add(bar)
    session.commit()
    return bar_out(bar)


@router.put("/{bar_id}", operation_id="updateBar")
def update_bar(bar_id: int, body: BarIn, session: SessionDep, user: UserDep) -> BarOut:
    bar = _owned_bar(session, user.id, bar_id)
    _check_unique(session, user.id, body.name, exclude=bar.id)
    bar.name, bar.name_key, bar.weight = body.name, bar_name_key(body.name), body.weight
    session.commit()
    return bar_out(bar)


@router.delete("/{bar_id}", operation_id="deleteBar", status_code=status.HTTP_204_NO_CONTENT)
def delete_bar(bar_id: int, session: SessionDep, user: UserDep) -> Response:
    session.delete(_owned_bar(session, user.id, bar_id))
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def bar_out(bar: Bar) -> BarOut:
    return BarOut(id=bar.id, name=bar.name, weight=bar.weight)


def bar_name_key(name: str) -> str:
    """What makes two bar names the same: case and surrounding spaces don't count."""
    return name.strip().casefold()


def _owned_bar(session: SessionDep, user_id: int, bar_id: int) -> Bar:
    bar = session.get(Bar, bar_id)
    if bar is None or bar.user_id != user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Bar not found")
    return bar


def _check_unique(session: SessionDep, user_id: int, name: str, exclude: int | None = None) -> None:
    query = select(Bar).where(Bar.user_id == user_id, Bar.name_key == bar_name_key(name))
    existing = session.scalars(query).first()
    if existing is not None and existing.id != exclude:
        raise HTTPException(status.HTTP_409_CONFLICT, f"You already have a bar named {existing.name!r}")
