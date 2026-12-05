"""Who is calling. AUTH_MODE=single: one local user owns everything."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .db import get_session
from .models import User

SINGLE_USER_LOGIN = "local"


def get_or_create_user(session: Session, login: str, display_name: str = "") -> User:
    query = select(User).where(User.login == login)
    user = session.scalars(query).first()
    if user is not None:
        return user
    try:
        user = User(login=login, display_name=display_name or login)
        session.add(user)
        session.commit()
    except IntegrityError:  # another request created the user first
        session.rollback()
        return session.scalars(query).one()
    return user


def current_user(request: Request, session: Annotated[Session, Depends(get_session)]) -> User:
    del request  # identity headers are read here in AUTH_MODE=tailscale (#23)
    return get_or_create_user(session, SINGLE_USER_LOGIN, "Me")


SessionDep = Annotated[Session, Depends(get_session)]
UserDep = Annotated[User, Depends(current_user)]
