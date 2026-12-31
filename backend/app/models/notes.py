import datetime as dt

from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.config import now
from app.database.session import Base
from app.models.common import fk


class Note(Base):
    __tablename__ = "notes"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = fk("users.id", index=True)
    team_id: Mapped[int] = fk("teams.id", index=True)
    question_id: Mapped[int | None] = fk("questions.id", ondelete="SET NULL", nullable=True, index=True)
    kind: Mapped[str] = mapped_column(String(20), default="note")  # note | explanation
    title: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text, default="")
    shared: Mapped[bool] = mapped_column(default=False)
    updated_at: Mapped[dt.datetime] = mapped_column(default=now, onupdate=now)


class MistakeLog(Base):
    __tablename__ = "mistake_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = fk("users.id", index=True)
    question_id: Mapped[int | None] = fk("questions.id", ondelete="SET NULL", nullable=True, index=True)
    mistake_type: Mapped[str] = mapped_column(String(30), default="other")
    attempted: Mapped[str] = mapped_column(Text, default="")
    stuck_at: Mapped[str] = mapped_column(Text, default="")
    mistake: Mapped[str] = mapped_column(Text)
    correct_approach: Mapped[str] = mapped_column(Text, default="")
    pattern: Mapped[str] = mapped_column(String(120), default="")
    complexity: Mapped[str] = mapped_column(String(120), default="")
    personal_notes: Mapped[str] = mapped_column(Text, default="")
    confidence: Mapped[int] = mapped_column(default=0)
    revisit_date: Mapped[dt.date | None] = mapped_column(nullable=True)
    created_at: Mapped[dt.datetime] = mapped_column(default=now)
