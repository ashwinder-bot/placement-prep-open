"""StudySession rows are the only record of study time; 'time spent' on an item is their sum."""
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.config import now
from app.models import DailyTask, StudySession


def _filter(user_id: int, task_id: int | None, question_id: int | None):
    links = []
    if task_id:
        links.append(StudySession.task_id == task_id)
    if question_id:
        links.append(StudySession.question_id == question_id)
    return (StudySession.user_id == user_id, StudySession.ended_at.is_not(None), or_(*links))


def total(db: Session, user_id: int, *, task_id: int | None = None, question_id: int | None = None) -> int:
    return sum(s.minutes for s in db.scalars(select(StudySession).where(*_filter(user_id, task_id, question_id))))


def set_total(db: Session, user_id: int, minutes: int, label: str, *, task: DailyTask | None = None,
              question_id: int | None = None) -> None:
    """Make the recorded time for an item equal `minutes`: add a session, or trim the newest ones."""
    task_id = task.id if task else None
    question_id = question_id or (task.question_id if task else None)
    rows = list(db.scalars(select(StudySession).where(*_filter(user_id, task_id, question_id))
                           .order_by(StudySession.started_at.desc(), StudySession.id.desc())))
    delta = minutes - sum(s.minutes for s in rows)
    if delta > 0:
        db.add(StudySession(user_id=user_id, task_id=task_id, question_id=question_id, started_at=now(),
                            ended_at=now(), minutes=delta, label=label[:200]))
    for s in rows:
        if delta >= 0:
            break
        cut = min(s.minutes, -delta)
        s.minutes -= cut
        delta += cut
        if s.minutes == 0:
            db.delete(s)
    db.flush()
