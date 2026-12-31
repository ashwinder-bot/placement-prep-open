import datetime as dt

from sqlalchemy import JSON, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.config import now
from app.database.session import Base
from app.models.common import fk


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True)
    name: Mapped[str] = mapped_column(String(80))
    password_hash: Mapped[str] = mapped_column(String(255))
    preferred_language: Mapped[str] = mapped_column(String(20), default="C++")
    token_version: Mapped[int] = mapped_column(default=0)
    recovery_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    totp_secret: Mapped[str | None] = mapped_column(String(40), nullable=True)
    totp_enabled: Mapped[bool] = mapped_column(default=False)
    totp_last_step: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[dt.datetime] = mapped_column(default=now)
    membership: Mapped["TeamMembership"] = relationship(back_populates="user", uselist=False)

    @property
    def team(self) -> "Team":
        return self.membership.team


class Team(Base):
    __tablename__ = "teams"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    invite_code: Mapped[str] = mapped_column(String(32), unique=True)
    weekly_question_target: Mapped[int] = mapped_column(default=25)
    weekly_hours_target: Mapped[int] = mapped_column(default=30)
    weights: Mapped[dict] = mapped_column(JSON)
    revision_intervals: Mapped[list] = mapped_column(JSON)
    members: Mapped[list["TeamMembership"]] = relationship(back_populates="team", order_by="TeamMembership.id")


class TeamMembership(Base):
    __tablename__ = "team_memberships"
    id: Mapped[int] = mapped_column(primary_key=True)
    team_id: Mapped[int] = fk("teams.id", index=True)
    user_id: Mapped[int] = fk("users.id", unique=True)
    team: Mapped[Team] = relationship(back_populates="members")
    user: Mapped[User] = relationship(back_populates="membership")
