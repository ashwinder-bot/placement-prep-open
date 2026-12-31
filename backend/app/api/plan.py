"""Study plan settings and daily tasks."""
import datetime as dt

from fastapi import APIRouter, HTTPException
from sqlalchemy import func, select

from app import schemas
from app.core.config import now, today
from app.core.deps import DB, Me, owned, team_member, visible_question
from app.models import DailyTask, Question, StudyPlan, StudySession, Topic
from app.services import planner, progress, serialize, time_tracking

router = APIRouter(tags=["planner"])


def get_plan(db, user_id: int) -> StudyPlan:
    return db.scalar(select(StudyPlan).where(StudyPlan.user_id == user_id))


def plan_out(plan: StudyPlan) -> dict:
    current = planner.day_number(plan, today())
    return {"start_date": plan.start_date, "duration_days": plan.duration_days, "target_date": plan.target_date,
            "current_day": current, "started": current >= 1,
            "days_until_start": max((plan.start_date - today()).days, 0),
            "days_remaining": max((plan.target_date - today()).days, 0)}


def tasks_out(db, user_id: int, tasks: list[DailyTask]) -> list[dict]:
    qids = {t.question_id for t in tasks if t.question_id}
    questions = {q.id: q for q in db.scalars(select(Question).where(Question.id.in_(qids)))}
    sessions = db.execute(select(StudySession.task_id, StudySession.question_id, StudySession.minutes).where(
        StudySession.user_id == user_id, StudySession.ended_at.is_not(None))).all()
    return [serialize.task(t, questions.get(t.question_id), sum(
        m for task_id, qid, m in sessions if task_id == t.id or (t.question_id and qid == t.question_id)))
        for t in tasks]


def day_tasks(db, user_id: int, date: dt.date) -> list[dict]:
    tasks = list(db.scalars(select(DailyTask).where(DailyTask.user_id == user_id, DailyTask.date == date)
                            .order_by(DailyTask.position, DailyTask.id)))
    return tasks_out(db, user_id, tasks)


@router.get("/plan")
def read_plan(user: Me, db: DB):
    return plan_out(get_plan(db, user.id))


@router.put("/plan")
def update_plan(body: schemas.PlanUpdate, user: Me, db: DB):
    plan = get_plan(db, user.id)
    plan.start_date, plan.duration_days = body.start_date, body.duration_days
    plan.target_date = body.target_date or planner.end_date(plan)
    if plan.target_date < plan.start_date or (plan.target_date - plan.start_date).days > 365:
        raise HTTPException(422, "Target date must be within a year after the start date")
    result = planner.generate(db, user, plan)
    db.commit()
    return {**plan_out(plan), **result}


@router.post("/plan/redistribute")
def redistribute(user: Me, db: DB):
    """Spread everything still unfinished over the remaining days."""
    result = planner.generate(db, user, get_plan(db, user.id))
    db.commit()
    return result


@router.get("/plan/days")
def days(user: Me, db: DB, member_id: int | None = None):
    member = team_member(user, member_id)
    plan = get_plan(db, member.id)
    tasks = db.scalars(select(DailyTask).where(DailyTask.user_id == member.id)
                       .order_by(DailyTask.date, DailyTask.position))
    topics = dict(db.execute(select(Question.id, Question.topic_id)).all())
    names = {t.id: t.name for t in db.scalars(select(Topic))}
    out: dict[dt.date, dict] = {}
    for t in tasks:
        day = out.setdefault(t.date, {"date": t.date, "day": planner.day_number(plan, t.date), "total": 0,
                                      "done": 0, "topics": [], "review": False})
        day["total"] += 1
        day["done"] += bool(t.progress and t.progress.completed_at)
        day["review"] = day["review"] or t.category == "assessment"
        if t.category == "dsa" and t.question_id and names[topics[t.question_id]] not in day["topics"]:
            day["topics"].append(names[topics[t.question_id]])
    return list(out.values())


@router.get("/plan/day")
def day(user: Me, db: DB, date: dt.date | None = None):
    plan = get_plan(db, user.id)
    date = date or max(today(), plan.start_date)
    overdue = sum(1 for t in db.scalars(select(DailyTask).where(
        DailyTask.user_id == user.id, DailyTask.date < today(),
        DailyTask.category.in_(["dsa", "core", "sql", "custom"])))
        if not (t.progress and t.progress.completed_at))
    return {"date": date, "day": planner.day_number(plan, date), "plan": plan_out(plan),
            "overdue": overdue, "tasks": day_tasks(db, user.id, date)}


@router.post("/tasks", status_code=201)
def create_task(body: schemas.TaskCreate, user: Me, db: DB):
    if body.question_id:
        visible_question(db, user, body.question_id)
    position = db.scalar(select(func.coalesce(func.max(DailyTask.position), 0)).where(
        DailyTask.user_id == user.id)) + 1
    task = DailyTask(user_id=user.id, date=body.date, title=body.title, category=body.category,
                     question_id=body.question_id, position=position, is_custom=True)
    db.add(task)
    db.commit()
    return tasks_out(db, user.id, [task])[0]


@router.patch("/tasks/{task_id}")
def update_task(task_id: int, body: schemas.TaskUpdate, user: Me, db: DB):
    task = owned(db, DailyTask, task_id, user)
    data = body.model_dump(exclude_unset=True)
    if data.get("date"):
        task.date = data["date"]
    if data.get("title"):
        task.title = data["title"]
        task.is_custom = True
    row = progress.task_progress(task)
    for field in ("notes", "confidence", "marked_revision"):
        if data.get(field) is not None:
            setattr(row, field, data[field])
    if "difficulty_experienced" in data:
        row.difficulty_experienced = data["difficulty_experienced"]
    if data.get("time_spent") is not None:
        time_tracking.set_total(db, user.id, data["time_spent"], task.title, task=task)

    if task.question_id:
        # Linked tasks and the question bank share one state.
        question = visible_question(db, user, task.question_id)
        changes = {k: data[k] for k in ("confidence", "difficulty_experienced", "marked_revision")
                   if data.get(k) is not None}
        if data.get("completed") is not None:
            changes["status"] = "completed" if data["completed"] else "not_started"
        if changes:
            progress.update(db, user, question, changes)
    if data.get("completed") is not None:
        row.completed_at = (row.completed_at or now()) if data["completed"] else None
    db.commit()
    return tasks_out(db, user.id, [task])[0]


@router.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int, user: Me, db: DB):
    db.delete(owned(db, DailyTask, task_id, user))
    db.commit()
