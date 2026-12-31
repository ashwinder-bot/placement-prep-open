"""Administrator reset for a student who has lost both their password and recovery code.

    python -m app.seed.reset_password student@example.com

Prints a temporary password once, turns two-step sign-in off and signs the student out everywhere.
"""
import argparse
import secrets

from sqlalchemy import select

from app.core.security import hash_password
from app.database.session import SessionLocal
from app.models import User


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("email")
    email = parser.parse_args().email.lower()
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == email))
        if user is None:
            raise SystemExit("No account with that email")
        password = secrets.token_urlsafe(12)
        user.password_hash = hash_password(password)
        user.totp_enabled, user.totp_secret = False, None
        user.token_version += 1
        db.commit()
    print(f"Temporary password for {email}: {password}")


if __name__ == "__main__":
    main()
