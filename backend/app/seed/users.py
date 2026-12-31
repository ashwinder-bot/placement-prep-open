"""Create the two student accounts in one team.

    python -m app.seed.users student1@example.com student2@example.com

Passwords are asked for interactively. With --generate, random ones are printed once instead.
"""
import argparse
import getpass
import secrets

from sqlalchemy import select

from app.database.session import SessionLocal
from app.models import User
from app.services import accounts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("emails", nargs=2)
    parser.add_argument("--names", nargs=2, default=["Student 1", "Student 2"])
    parser.add_argument("--generate", action="store_true")
    args = parser.parse_args()
    with SessionLocal() as db:
        team = None
        for name, email in zip(args.names, args.emails, strict=True):
            existing = db.scalar(select(User).where(User.email == email.lower()))
            if existing:
                team = team or existing.team
                print(f"{email} already exists, skipped")
                continue
            if args.generate:
                password = secrets.token_urlsafe(9)
            else:
                password = getpass.getpass(f"Password for {name} (min 8 characters): ")
                if len(password) < 8:
                    raise SystemExit("Password too short")
            user = accounts.create_user(db, name, email, password, team)
            db.commit()
            db.refresh(user)
            team = user.team
            print(f"Created {name} <{email}>" + (f"  password: {password}" if args.generate else ""))
        print(f"Team invite code: {team.invite_code}")


if __name__ == "__main__":
    main()
