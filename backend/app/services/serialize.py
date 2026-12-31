"""ORM rows to plain JSON dictionaries."""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import DailyTask, Question, RevisionSchedule, StudySession, UserQuestionProgress


def row(obj, *exclude: str) -> dict:
    return {c.name: getattr(obj, c.name) for c in obj.__table__.columns if c.name not in exclude}


def question(q: Question, *, details: bool = False) -> dict:
    out = {
        "id": q.id, "code": q.code, "kind": q.kind, "track": q.track, "title": q.title,
        "topic_id": q.topic_id, "topic": q.topic.name, "subtopic": q.subtopic.name if q.subtopic else "",
        "pattern": q.pattern.name if q.pattern else "", "difficulty": q.difficulty, "priority": q.priority,
        "lc_number": q.lc_number, "url": q.url, "source": q.source, "premium": q.premium,
        "est_minutes": q.est_minutes, "time_complexity": q.time_complexity, "space_complexity": q.space_complexity,
        "hint": q.hint, "recommended_day": q.recommended_day, "custom": q.team_id is not None,
    }
    if details:
        out["details"] = q.details or {}
    return out


def progress(p: UserQuestionProgress | None) -> dict:
    if p is None:
        return {"status": "not_started", "outcome": None, "confidence": 0, "difficulty_experienced": None,
                "notes": "", "marked_revision": False, "mastered": False, "completed_at": None}
    return row(p, "id", "user_id", "question_id")


def revision_state(rows: list[RevisionSchedule], p, today) -> str:
    if p is not None and p.mastered:
        return "mastered"
    pending = [r for r in rows if r.status == "pending"]
    if not pending:
        return "none"
    return "due" if min(r.due_date for r in pending) <= today else "scheduled"


def question_minutes(db: Session, user_id: int, question_id: int) -> int:
    return db.scalar(select(func.coalesce(func.sum(StudySession.minutes), 0)).where(
        StudySession.user_id == user_id, StudySession.question_id == question_id))


def task(t: DailyTask, q: Question | None, minutes: int) -> dict:
    p = t.progress
    return {
        "id": t.id, "date": t.date, "category": t.category, "title": t.title, "question_id": t.question_id,
        "is_custom": t.is_custom, "completed": bool(p and p.completed_at), "time_spent": minutes,
        "notes": p.notes if p else "", "confidence": p.confidence if p else 0,
        "difficulty_experienced": p.difficulty_experienced if p else None,
        "marked_revision": bool(p and p.marked_revision),
        "question": question(q) if q else None,
    }
