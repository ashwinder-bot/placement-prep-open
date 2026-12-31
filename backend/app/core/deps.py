from typing import Annotated

from fastapi import Cookie, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.security import decode_token
from app.database.session import get_db
from app.models import Question, User

COOKIE = "pp_session"
DB = Annotated[Session, Depends(get_db)]


def current_user(db: DB, pp_session: Annotated[str | None, Cookie()] = None) -> User:
    decoded = decode_token(pp_session) if pp_session else None
    user = db.get(User, decoded[0]) if decoded else None
    if user is None or user.token_version != decoded[1]:
        raise HTTPException(401, "Please sign in")
    return user


Me = Annotated[User, Depends(current_user)]


def team_member(user: User, member_id: int | None) -> User:
    """Return a teammate (or self). Anything outside the team is reported as not found."""
    if member_id is None or member_id == user.id:
        return user
    for m in user.team.members:
        if m.user_id == member_id:
            return m.user
    raise HTTPException(404, "Member not found")


def visible_question(db: Session, user: User, question_id: int) -> Question:
    q = db.get(Question, question_id)
    if q is None or (q.team_id is not None and q.team_id != user.team.id):
        raise HTTPException(404, "Question not found")
    return q


def owned(db: Session, model, item_id: int, user: User, column: str = "user_id"):
    item = db.get(model, item_id)
    if item is None or getattr(item, column) != user.id:
        raise HTTPException(404, "Not found")
    return item
