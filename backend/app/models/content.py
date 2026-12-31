"""Shared study content. team_id is NULL for seeded content and set for items a team added itself."""
from sqlalchemy import JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.common import fk


class Topic(Base):
    __tablename__ = "topics"
    __table_args__ = (UniqueConstraint("key"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    key: Mapped[str] = mapped_column(String(160))
    track: Mapped[str] = mapped_column(String(20), index=True)
    slug: Mapped[str] = mapped_column(String(80))
    name: Mapped[str] = mapped_column(String(120))
    position: Mapped[int] = mapped_column(default=0)
    team_id: Mapped[int | None] = fk("teams.id", nullable=True)


class Subtopic(Base):
    __tablename__ = "subtopics"
    __table_args__ = (UniqueConstraint("topic_id", "name"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    topic_id: Mapped[int] = fk("topics.id", index=True)
    name: Mapped[str] = mapped_column(String(120))
    position: Mapped[int] = mapped_column(default=0)


class QuestionPattern(Base):
    __tablename__ = "question_patterns"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)


class Question(Base):
    """A study item: a coding/SQL problem, a theory concept or a design exercise."""

    __tablename__ = "questions"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True)
    seed_key: Mapped[str | None] = mapped_column(String(300), unique=True, nullable=True)
    kind: Mapped[str] = mapped_column(String(20))  # coding | sql | concept | design
    track: Mapped[str] = mapped_column(String(20), index=True)
    topic_id: Mapped[int] = fk("topics.id", index=True)
    subtopic_id: Mapped[int | None] = fk("subtopics.id", ondelete="SET NULL", nullable=True)
    pattern_id: Mapped[int | None] = fk("question_patterns.id", ondelete="SET NULL", nullable=True)
    title: Mapped[str] = mapped_column(String(255), index=True)
    difficulty: Mapped[str] = mapped_column(String(10), default="Medium")
    priority: Mapped[str] = mapped_column(String(12), default="Important")
    lc_number: Mapped[int | None] = mapped_column(nullable=True)
    url: Mapped[str] = mapped_column(String(500), default="")
    source: Mapped[str] = mapped_column(String(40), default="")
    premium: Mapped[bool] = mapped_column(default=False)
    est_minutes: Mapped[int] = mapped_column(default=30)
    time_complexity: Mapped[str] = mapped_column(String(60), default="")
    space_complexity: Mapped[str] = mapped_column(String(60), default="")
    hint: Mapped[str] = mapped_column(Text, default="")
    details: Mapped[dict] = mapped_column(JSON, default=dict)
    position: Mapped[int] = mapped_column(default=0, index=True)
    recommended_day: Mapped[int | None] = mapped_column(nullable=True)
    team_id: Mapped[int | None] = fk("teams.id", nullable=True)
    topic: Mapped[Topic] = relationship(lazy="joined")
    subtopic: Mapped[Subtopic | None] = relationship(lazy="joined")
    pattern: Mapped[QuestionPattern | None] = relationship(lazy="joined")
