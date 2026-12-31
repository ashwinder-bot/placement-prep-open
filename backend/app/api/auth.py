import secrets

from fastapi import APIRouter, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app import schemas
from app.core import security
from app.core.config import get_settings
from app.core.deps import COOKIE, DB, Me
from app.models import Team, User
from app.services import accounts

router = APIRouter(tags=["auth"])


def _set_cookie(response: Response, user: User) -> None:
    s = get_settings()
    response.set_cookie(COOKIE, security.create_token(user.id, user.token_version), httponly=True, samesite="lax",
                        secure=s.secure_cookies, max_age=s.session_days * 86400, path="/")


def user_out(user: User) -> dict:
    return {"id": user.id, "name": user.name, "email": user.email,
            "preferred_language": user.preferred_language, "team_id": user.team.id}


@router.get("/config")
def config():
    return {"signup_code_required": bool(get_settings().signup_code)}


@router.post("/auth/register", status_code=201)
def register(body: schemas.Register, request: Request, response: Response, db: DB):
    key = f"register:{request.client.host if request.client else ''}"
    security.check_throttle(key)
    required = get_settings().signup_code
    if required and not secrets.compare_digest(body.signup_code.encode(), required.encode()):
        security.record_failure(key)
        raise HTTPException(403, "Wrong signup code")
    team = None
    if body.invite_code:
        team = db.scalar(select(Team).where(Team.invite_code == body.invite_code))
        if team is None:
            security.record_failure(key)
            raise HTTPException(404, "Invite code not recognised")
    try:
        user = accounts.create_user(db, body.name, body.email, body.password, team)
    except (accounts.AccountError, IntegrityError) as exc:
        db.rollback()
        raise HTTPException(409, str(exc) if isinstance(exc, accounts.AccountError)
                            else "That email is already registered") from exc
    db.commit()
    db.refresh(user)
    _set_cookie(response, user)
    return user_out(user)


@router.post("/auth/login")
def login(body: schemas.Login, request: Request, response: Response, db: DB):
    key = f"login:{body.email.lower()}:{request.client.host if request.client else ''}"
    security.check_throttle(key)
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if not security.verify_password(body.password, user.password_hash if user else security.DUMMY_HASH) or not user:
        security.record_failure(key)
        raise HTTPException(401, "Wrong email or password")
    security.clear_failures(key)
    _set_cookie(response, user)
    return user_out(user)


@router.post("/auth/logout", status_code=204)
def logout(response: Response):
    response.delete_cookie(COOKIE, path="/")


@router.get("/auth/me")
def me(user: Me):
    return user_out(user)


@router.patch("/auth/me")
def update_me(body: schemas.ProfileUpdate, user: Me, response: Response, db: DB):
    if body.name:
        user.name = body.name
    if body.preferred_language:
        user.preferred_language = body.preferred_language
    if body.new_password:
        if not security.verify_password(body.current_password or "", user.password_hash):
            raise HTTPException(400, "Current password is wrong")
        user.password_hash = security.hash_password(body.new_password)
        user.token_version += 1
        _set_cookie(response, user)
    db.commit()
    return user_out(user)
