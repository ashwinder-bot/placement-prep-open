import secrets

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings, today
from app.core.security import hash_password, new_invite_code
from app.models import StudyPlan, Team, TeamMembership, User
from app.services import planner
from app.services.scoring import DEFAULT_WEIGHTS

class AccountError(ValueError):
    pass


def create_user(db: Session, name: str, email: str, password: str, team: Team | None) -> User:
    email = email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise AccountError("That email is already registered")
    if team is None:
        team = Team(name=f"{name}'s prep team", invite_code=new_invite_code(), weights=dict(DEFAULT_WEIGHTS),
                    revision_intervals=[1, 3, 7, 14, 30])
        db.add(team)
        db.flush()
    elif db.scalar(select(func.count()).select_from(TeamMembership).where(TeamMembership.team_id == team.id)) >= get_settings().group_size:
        raise AccountError("This group is full")
    user = User(name=name, email=email, password_hash=hash_password(password),
                token_version=secrets.randbelow(1_000_000))  # so an old cookie never matches a reused id
    user.membership = TeamMembership(team=team)
    db.add(user)
    db.flush()
    start = get_settings().default_start_date or today()
    plan = StudyPlan(user_id=user.id, start_date=start, duration_days=90, target_date=start)
    plan.target_date = planner.end_date(plan)
    db.add(plan)
    db.flush()
    planner.generate(db, user, plan)
    return user


def delete_user(db: Session, user: User) -> None:
    """Remove a student and everything of theirs. The database cascades; an emptied group goes too."""
    team_id = user.team.id
    db.execute(delete(User).where(User.id == user.id))
    if not db.scalar(select(func.count()).select_from(TeamMembership).where(TeamMembership.team_id == team_id)):
        db.execute(delete(Team).where(Team.id == team_id))
