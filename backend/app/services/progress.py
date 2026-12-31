"""All changes to a student's question state go through here so tasks and revisions stay in sync."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import now
from app.models import DailyTask, Question, User, UserQuestionProgress, UserTaskProgress
from app.services import revision

DONE_STATES = ("completed", "needs_practice")


def get_or_create(db: Session, user_id: int, question_id: int) -> UserQuestionProgress:
    row = db.scalar(select(UserQuestionProgress).where(
        UserQuestionProgress.user_id == user_id, UserQuestionProgress.question_id == question_id))
    if row is None:
        row = UserQuestionProgress(user_id=user_id, question_id=question_id, status="not_started",
                                   confidence=0, notes="", marked_revision=False, mastered=False)
        db.add(row)
        db.flush()
    return row


def task_progress(task: DailyTask) -> UserTaskProgress:
    if task.progress is None:
        task.progress = UserTaskProgress(notes="", confidence=0, marked_revision=False)
    return task.progress


def sync_tasks(db: Session, user_id: int, progress: UserQuestionProgress) -> None:
    for task in db.scalars(select(DailyTask).where(
            DailyTask.user_id == user_id, DailyTask.question_id == progress.question_id)):
        row = task_progress(task)
        row.completed_at = (row.completed_at or progress.completed_at) if progress.completed_at else None


def update(db: Session, user: User, question: Question, changes: dict) -> UserQuestionProgress:
    row = get_or_create(db, user.id, question.id)
    was_done, old_outcome = row.completed_at is not None, row.outcome
    for field in ("status", "outcome", "confidence", "difficulty_experienced", "notes", "marked_revision"):
        if field in changes and (changes[field] is not None or field in ("outcome", "difficulty_experienced")):
            setattr(row, field, changes[field])

    if changes.get("outcome"):
        if row.status not in DONE_STATES:
            row.status = "completed"
        row.mastered = row.outcome == "mastered"
        if row.outcome in ("solution", "need_practice"):
            row.status = "needs_practice"
        elif changes.get("status") is None:
            row.status = "completed"

    done = row.status in DONE_STATES
    if done and not was_done:
        row.completed_at = now()
        revision.schedule(db, user, row)
    elif not done and was_done:
        row.completed_at, row.mastered, row.outcome = None, False, None
        revision.cancel(db, user.id, question.id, include_done=True)
    elif done and row.outcome != old_outcome:
        revision.schedule(db, user, row)

    if row.marked_revision and not revision.pending(db, user.id, question.id):
        revision._add(db, user.id, question.id, now().date(), (1,))
    db.flush()
    sync_tasks(db, user.id, row)
    return row
