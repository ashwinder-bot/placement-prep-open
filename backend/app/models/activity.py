import datetime as dt

from sqlalchemy import JSON, Index, String, Text, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.config import now
from app.database.session import Base
from app.models.common import fk


class StudySession(Base):
    """The single source of truth for study time. ended_at is NULL while a timer is running."""

    __tablename__ = "study_sessions"
    __table_args__ = (
        Index("uq_one_running_timer", "user_id", unique=True,
              sqlite_where=text("ended_at IS NULL"), postgresql_where=text("ended_at IS NULL")),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = fk("users.id", index=True)
    question_id: Mapped[int | None] = fk("questions.id", ondelete="SET NULL", nullable=True)
    task_id: Mapped[int | None] = fk("daily_tasks.id", ondelete="SET NULL", nullable=True)
    started_at: Mapped[dt.datetime] = mapped_column(default=now)
    ended_at: Mapped[dt.datetime | None] = mapped_column(nullable=True)
    minutes: Mapped[int] = mapped_column(default=0)
    label: Mapped[str] = mapped_column(String(200), default="")
    shared: Mapped[bool] = mapped_column(default=False)
    joined_from_id: Mapped[int | None] = fk("study_sessions.id", ondelete="SET NULL", nullable=True)


class RevisionSchedule(Base):
    __tablename__ = "revision_schedules"
    __table_args__ = (Index("ix_revision_user_due", "user_id", "status", "due_date"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = fk("users.id")
    question_id: Mapped[int] = fk("questions.id", index=True)
    interval_days: Mapped[int]
    due_date: Mapped[dt.date]
    status: Mapped[str] = mapped_column(String(10), default="pending")  # pending | done


class RevisionAttempt(Base):
    __tablename__ = "revision_attempts"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = fk("users.id", index=True)
    question_id: Mapped[int] = fk("questions.id", index=True)
    outcome: Mapped[str] = mapped_column(String(20))
    confidence: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[dt.datetime] = mapped_column(default=now)


class MockInterview(Base):
    __tablename__ = "mock_interviews"
    id: Mapped[int] = mapped_column(primary_key=True)
    interviewer_id: Mapped[int] = fk("users.id", index=True)
    candidate_id: Mapped[int] = fk("users.id", index=True)
    date: Mapped[dt.date]
    area: Mapped[str] = mapped_column(String(30))
    questions_asked: Mapped[str] = mapped_column(Text, default="")
    correctness: Mapped[int]
    communication: Mapped[int]
    problem_solving: Mapped[int]
    time_complexity: Mapped[int]
    code_quality: Mapped[int]
    confidence: Mapped[int]
    overall: Mapped[float]
    feedback: Mapped[str] = mapped_column(Text, default="")
    improvements: Mapped[str] = mapped_column(Text, default="")


class QuizQuestion(Base):
    __tablename__ = "quiz_questions"
    __table_args__ = (UniqueConstraint("category", "prompt"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    category: Mapped[str] = mapped_column(String(60), index=True)
    prompt: Mapped[str] = mapped_column(String(500))
    options: Mapped[list] = mapped_column(JSON)
    answer: Mapped[int]
    explanation: Mapped[str] = mapped_column(Text, default="")


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = fk("users.id", index=True)
    category: Mapped[str] = mapped_column(String(60))
    question_ids: Mapped[list] = mapped_column(JSON)
    minutes_allowed: Mapped[int]
    started_at: Mapped[dt.datetime] = mapped_column(default=now)
    submitted_at: Mapped[dt.datetime | None] = mapped_column(nullable=True)


class AssessmentResult(Base):
    __tablename__ = "assessment_results"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = fk("users.id", index=True)
    date: Mapped[dt.date]
    title: Mapped[str] = mapped_column(String(200))
    category: Mapped[str] = mapped_column(String(60))
    score: Mapped[float]
    max_score: Mapped[float]
    accuracy: Mapped[float]
    minutes_taken: Mapped[int] = mapped_column(default=0)
    weak_areas: Mapped[str] = mapped_column(Text, default="")
    mistakes: Mapped[str] = mapped_column(Text, default="")
    source: Mapped[str] = mapped_column(String(20), default="external")  # practice | external
