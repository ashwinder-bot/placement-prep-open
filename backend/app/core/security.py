import datetime as dt
import hashlib
import secrets
import time
from collections import defaultdict

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error, InvalidHashError
from fastapi import HTTPException

from app.core.config import get_settings

_hasher = PasswordHasher()
_failures: dict[str, list[float]] = defaultdict(list)
MAX_FAILURES, WINDOW_SECONDS = 8, 300


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    try:
        return _hasher.verify(hashed, password)
    except (Argon2Error, InvalidHashError):
        return False


DUMMY_HASH = hash_password(secrets.token_hex(16))


def create_token(user_id: int, version: int) -> str:
    expires = dt.datetime.now(dt.UTC) + dt.timedelta(days=get_settings().session_days)
    return jwt.encode({"sub": str(user_id), "ver": version, "exp": expires}, get_settings().secret_key,
                      algorithm="HS256")


def decode_token(token: str) -> tuple[int, int] | None:
    try:
        data = jwt.decode(token, get_settings().secret_key, algorithms=["HS256"])
        return int(data["sub"]), int(data["ver"])
    except (jwt.PyJWTError, KeyError, ValueError):
        return None


def new_invite_code() -> str:
    return secrets.token_urlsafe(9)


def new_recovery_code() -> str:
    text = secrets.token_hex(10).upper()
    return "-".join(text[i:i + 5] for i in range(0, 20, 5))


def hash_recovery_code(code: str) -> str:
    """The code is long and random, so a fast hash is enough. Dashes, spaces and case are ignored."""
    return hashlib.sha256("".join(c for c in code.upper() if c.isalnum()).encode()).hexdigest()


def check_throttle(key: str) -> None:
    """Simple in-memory brute-force guard (per process)."""
    cutoff = time.monotonic() - WINDOW_SECONDS
    _failures[key] = [t for t in _failures[key] if t > cutoff]
    if len(_failures[key]) >= MAX_FAILURES:
        raise HTTPException(429, "Too many failed attempts. Try again in a few minutes.")


def record_failure(key: str) -> None:
    _failures[key].append(time.monotonic())


def clear_failures(key: str) -> None:
    _failures.pop(key, None)
