"""Spaced repetition. Difficult problems get extra, earlier reviews."""
import datetime as dt

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.config import now, today
from app.models import RevisionAttempt, RevisionSchedule, User, UserQuestionProgress

SUCCESS = {"independent", "hint", "mastered"}
EXTRA = {"hint": (2,), "solution": (2, 5), "need_practice": (2, 5)}


def pending(db: Session, user_id: int, question_id: int) -> list[RevisionSchedule]:
    return list(db.scalars(select(RevisionSchedule).where(
        RevisionSchedule.user_id == user_id, RevisionSchedule.question_id == question_id,
        RevisionSchedule.status == "pending").order_by(RevisionSchedule.due_date)))


def cancel(db: Session, user_id: int, question_id: int, *, include_done: bool = False) -> None:
    stmt = delete(RevisionSchedule).where(
        RevisionSchedule.user_id == user_id, RevisionSchedule.question_id == question_id)
    if not include_done:
        stmt = stmt.where(RevisionSchedule.status == "pending")
    db.execute(stmt)


def _add(db: Session, user_id: int, question_id: int, base: dt.date, offsets) -> None:
    taken = {s.due_date for s in pending(db, user_id, question_id)}
    for offset in offsets:
        due = base + dt.timedelta(days=offset)
        if due not in taken:
            db.add(RevisionSchedule(user_id=user_id, question_id=question_id, interval_days=offset, due_date=due))
            taken.add(due)
    db.flush()


def schedule(db: Session, user: User, progress: UserQuestionProgress) -> None:
    """Called when a question is completed (or its outcome changes)."""
    cancel(db, user.id, progress.question_id)
    if progress.mastered:
        return
    base = progress.completed_at.date()
    done = {s.interval_days for s in db.scalars(select(RevisionSchedule).where(
        RevisionSchedule.user_id == user.id, RevisionSchedule.question_id == progress.question_id))}
    offsets = [d for d in (*user.team.revision_intervals, *EXTRA.get(progress.outcome, ())) if d not in done]
    _add(db, user.id, progress.question_id, base, offsets)


def record_attempt(db: Session, user: User, progress: UserQuestionProgress, outcome: str, confidence: int) -> None:
    queue = pending(db, user.id, progress.question_id)
    due = [s for s in queue if s.due_date <= today()]
    for s in due or queue[:1]:
        s.status = "done"
    db.add(RevisionAttempt(user_id=user.id, question_id=progress.question_id, outcome=outcome,
                           confidence=confidence, created_at=now()))
    db.flush()
    progress.outcome = outcome
    progress.confidence = confidence
    progress.mastered = outcome == "mastered"
    progress.status = "needs_practice" if outcome in ("solution", "need_practice") else "completed"
    if progress.mastered:
        cancel(db, user.id, progress.question_id)
    else:
        _add(db, user.id, progress.question_id, today(), EXTRA.get(outcome, ()))
