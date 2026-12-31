"""Time-based one-time codes (RFC 6238), as used by authenticator apps."""
import base64
import hashlib
import hmac
import secrets
import struct
import time
from urllib.parse import quote

PERIOD, DIGITS = 30, 6


def new_secret() -> str:
    return base64.b32encode(secrets.token_bytes(20)).decode()


def code_at(secret: str, step: int) -> str:
    digest = hmac.new(base64.b32decode(secret), struct.pack(">Q", step), hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    number = struct.unpack(">I", digest[offset:offset + 4])[0] & 0x7FFFFFFF
    return str(number % 10**DIGITS).zfill(DIGITS)


def matching_step(secret: str, code: str, after: int = 0) -> int | None:
    """The time step the code belongs to, allowing 30 s of clock drift. Steps up to `after` are already used."""
    now = int(time.time()) // PERIOD
    for step in (now - 1, now, now + 1):
        if step > after and hmac.compare_digest(code_at(secret, step).encode(), code.encode()):
            return step
    return None


def uri(secret: str, email: str) -> str:
    return f"otpauth://totp/{quote('Placement Prep')}:{quote(email)}?secret={secret}&issuer={quote('Placement Prep')}"
