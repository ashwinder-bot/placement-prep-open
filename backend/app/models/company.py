import datetime as dt

from sqlalchemy import JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database.session import Base
from app.models.common import fk


class Company(Base):
    __tablename__ = "companies"
    __table_args__ = (UniqueConstraint("team_id", "name"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    category: Mapped[str] = mapped_column(String(30), default="product")
    careers_url: Mapped[str] = mapped_column(String(500), default="")
    profile: Mapped[dict] = mapped_column(JSON, default=dict)
    team_id: Mapped[int | None] = fk("teams.id", nullable=True)


class CompanyApplication(Base):
    """One student's tracking data for a company, including facts they verified themselves."""

    __tablename__ = "company_applications"
    __table_args__ = (UniqueConstraint("user_id", "company_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = fk("users.id", index=True)
    company_id: Mapped[int] = fk("companies.id")
    status: Mapped[str] = mapped_column(String(20), default="not_applied")
    assessment_date: Mapped[dt.date | None] = mapped_column(nullable=True)
    interview_date: Mapped[dt.date | None] = mapped_column(nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="")
    verified_info: Mapped[str] = mapped_column(Text, default="")
    verified_source: Mapped[str] = mapped_column(String(500), default="")


class QuestionCompany(Base):
    """A team's own tag: 'we saw or were asked this for company X'."""

    __tablename__ = "question_companies"
    __table_args__ = (UniqueConstraint("team_id", "question_id", "company_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    team_id: Mapped[int] = fk("teams.id")
    question_id: Mapped[int] = fk("questions.id")
    company_id: Mapped[int] = fk("companies.id", index=True)


class ScheduleEvent(Base):
    """Calendar entries: study sessions, assessments, interviews, deadlines, custom."""

    __tablename__ = "schedule_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = fk("users.id", index=True)
    team_id: Mapped[int] = fk("teams.id", index=True)
    company_id: Mapped[int | None] = fk("companies.id", ondelete="SET NULL", nullable=True)
    kind: Mapped[str] = mapped_column(String(20))
    title: Mapped[str] = mapped_column(String(200))
    date: Mapped[dt.date] = mapped_column(index=True)
    time: Mapped[str] = mapped_column(String(5), default="")
    notes: Mapped[str] = mapped_column(Text, default="")
    shared: Mapped[bool] = mapped_column(default=False)
    done: Mapped[bool] = mapped_column(default=False)
