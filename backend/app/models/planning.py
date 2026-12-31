import datetime as dt

from sqlalchemy import JSON, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.common import fk


class StudyPlan(Base):
    __tablename__ = "study_plans"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = fk("users.id", unique=True)
    start_date: Mapped[dt.date]
    duration_days: Mapped[int] = mapped_column(default=90)
    target_date: Mapped[dt.date]


class DailyTask(Base):
    __tablename__ = "daily_tasks"
    __table_args__ = (Index("ix_daily_tasks_user_date", "user_id", "date"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = fk("users.id")
    date: Mapped[dt.date]
    category: Mapped[str] = mapped_column(String(20))
    title: Mapped[str] = mapped_column(String(400))
    question_id: Mapped[int | None] = fk("questions.id", nullable=True, index=True)
    position: Mapped[int] = mapped_column(default=0)
    is_custom: Mapped[bool] = mapped_column(default=False)
    progress: Mapped["UserTaskProgress | None"] = relationship(
        cascade="all, delete-orphan", uselist=False, lazy="selectin")


class UserTaskProgress(Base):
    __tablename__ = "user_task_progress"
    id: Mapped[int] = mapped_column(primary_key=True)
    task_id: Mapped[int] = fk("daily_tasks.id", unique=True)
    completed_at: Mapped[dt.datetime | None] = mapped_column(nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="")
    difficulty_experienced: Mapped[int | None] = mapped_column(nullable=True)
    confidence: Mapped[int] = mapped_column(default=0)
    marked_revision: Mapped[bool] = mapped_column(default=False)


class UserQuestionProgress(Base):
    __tablename__ = "user_question_progress"
    __table_args__ = (UniqueConstraint("user_id", "question_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = fk("users.id", index=True)
    question_id: Mapped[int] = fk("questions.id", index=True)
    status: Mapped[str] = mapped_column(String(20), default="not_started")
    outcome: Mapped[str | None] = mapped_column(String(20), nullable=True)
    confidence: Mapped[int] = mapped_column(default=0)
    difficulty_experienced: Mapped[int | None] = mapped_column(nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="")
    marked_revision: Mapped[bool] = mapped_column(default=False)
    mastered: Mapped[bool] = mapped_column(default=False)
    completed_at: Mapped[dt.datetime | None] = mapped_column(nullable=True)


class ReadinessSnapshot(Base):
    __tablename__ = "readiness_snapshots"
    __table_args__ = (UniqueConstraint("user_id", "date"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = fk("users.id")
    date: Mapped[dt.date]
    overall: Mapped[float]
    components: Mapped[dict] = mapped_column(JSON)
