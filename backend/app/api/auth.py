import secrets

from email_validator import EmailNotValidError, validate_email
from fastapi import APIRouter, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app import schemas
from app.core import security, totp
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
            "preferred_language": user.preferred_language, "team_id": user.team.id,
            "two_factor": user.totp_enabled, "has_recovery_code": user.recovery_hash is not None}


def _issue_recovery_code(user: User) -> str:
    code = security.new_recovery_code()
    user.recovery_hash = security.hash_recovery_code(code)
    return code


def _confirm_password(user: User, password: str) -> None:
    key = f"confirm:{user.id}"
    security.check_throttle(key)
    if not security.verify_password(password, user.password_hash):
        security.record_failure(key)
        raise HTTPException(400, "Password is wrong")
    security.clear_failures(key)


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
    if get_settings().check_email_domain:
        try:
            validate_email(body.email, check_deliverability=True, timeout=5)
        except EmailNotValidError as exc:
            security.record_failure(key)
            raise HTTPException(422, "That email domain cannot receive mail. Check the spelling.") from exc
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
    code = _issue_recovery_code(user)
    db.commit()
    db.refresh(user)
    _set_cookie(response, user)
    return {**user_out(user), "recovery_code": code}


@router.post("/auth/login")
def login(body: schemas.Login, request: Request, response: Response, db: DB):
    key = f"login:{body.email.lower()}:{request.client.host if request.client else ''}"
    security.check_throttle(key)
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if not security.verify_password(body.password, user.password_hash if user else security.DUMMY_HASH) or not user:
        security.record_failure(key)
        raise HTTPException(401, "Wrong email or password")
    if user.totp_enabled:
        if not body.otp:
            raise HTTPException(401, "Enter the code from your authenticator app")
        step = totp.matching_step(user.totp_secret, body.otp, user.totp_last_step)
        if step is None:
            security.record_failure(key)
            raise HTTPException(401, "That code is wrong or already used")
        user.totp_last_step = step
        db.commit()
    security.clear_failures(key)
    _set_cookie(response, user)
    return user_out(user)


@router.post("/auth/reset")
def reset_password(body: schemas.PasswordReset, request: Request, response: Response, db: DB):
    """Self-service reset. The recovery code also covers a lost phone, so it turns two-step sign-in off."""
    key = f"reset:{body.email.lower()}:{request.client.host if request.client else ''}"
    security.check_throttle(key)
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    given = security.hash_recovery_code(body.recovery_code)
    if not user or not user.recovery_hash or not secrets.compare_digest(given, user.recovery_hash):
        security.record_failure(key)
        raise HTTPException(401, "Wrong email or recovery code")
    security.clear_failures(key)
    security.clear_failures(f"login:{user.email}:{request.client.host if request.client else ''}")
    user.password_hash = security.hash_password(body.new_password)
    user.totp_enabled, user.totp_secret = False, None
    user.token_version += 1
    code = _issue_recovery_code(user)  # each code works once
    db.commit()
    _set_cookie(response, user)
    return {**user_out(user), "recovery_code": code}


@router.post("/auth/recovery-code")
def recovery_code(body: schemas.PasswordConfirm, user: Me, db: DB):
    _confirm_password(user, body.password)
    code = _issue_recovery_code(user)
    db.commit()
    return {"recovery_code": code}


@router.post("/auth/2fa/setup")
def two_factor_setup(body: schemas.PasswordConfirm, user: Me, db: DB):
    _confirm_password(user, body.password)
    if user.totp_enabled:
        raise HTTPException(409, "Two-step sign-in is already on")
    user.totp_secret = totp.new_secret()
    db.commit()
    return {"secret": user.totp_secret, "uri": totp.uri(user.totp_secret, user.email)}


@router.post("/auth/2fa/enable")
def two_factor_enable(body: schemas.OtpCode, user: Me, db: DB):
    key = f"2fa:{user.id}"
    security.check_throttle(key)
    step = totp.matching_step(user.totp_secret, body.code) if user.totp_secret else None
    if step is None:
        security.record_failure(key)
        raise HTTPException(400, "That code does not match. Check the time on your phone and try again.")
    user.totp_enabled, user.totp_last_step = True, step
    db.commit()
    return user_out(user)


@router.post("/auth/2fa/disable")
def two_factor_disable(body: schemas.PasswordConfirm, user: Me, db: DB):
    _confirm_password(user, body.password)
    user.totp_enabled, user.totp_secret = False, None
    db.commit()
    return user_out(user)


@router.post("/auth/delete-account", status_code=204)
def delete_account(body: schemas.PasswordConfirm, user: Me, response: Response, db: DB):
    _confirm_password(user, body.password)
    accounts.delete_user(db, user)
    db.commit()
    response.delete_cookie(COOKIE, path="/")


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
