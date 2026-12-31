"""Builds the day-by-day roadmap.

Rules:
* DSA follows the seeded order exactly (Trees, then DP, then Graphs, ...); it is never re-sorted.
* 3 to 5 DSA problems per study day, balanced by difficulty.
* Every 7th day is revision and assessment.
* Regenerating keeps every task the student has touched and every custom task.
"""
import datetime as dt
import math
from collections import defaultdict
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import today
from app.models import DailyTask, Question, StudyPlan, StudySession, User, UserQuestionProgress

PER_DAY = {60: 5.0, 75: 4.5, 90: 4.0}
LOAD = {"Easy": 1.0, "Medium": 1.4, "Hard": 2.2}
CS_ROTATION = ["oop", "dbms", "os", "cn"]


@dataclass
class Planned:
    day: int
    category: str
    title: str
    question_id: int | None = None


def is_review_day(day: int) -> bool:
    return day % 7 == 0


def _select_dsa(pool: list[Question], capacity: int) -> list[Question]:
    """Keep the highest priorities that fit, preserving roadmap order."""
    chosen: set[int] = set()
    for priority in ("Must Do", "Important", "Optional"):
        for q in pool:
            if len(chosen) >= capacity:
                break
            if q.priority == priority:
                chosen.add(q.id)
    return [q for q in pool if q.id in chosen]


def _pack(items: list[Question], days: list[int], first_day_cap: int | None) -> dict[int, list[Question]]:
    out: dict[int, list[Question]] = {}
    index = 0
    remaining_load = sum(LOAD[q.difficulty] for q in items)
    for n, day in enumerate(days):
        left, days_left = len(items) - index, len(days) - n
        if left <= 0:
            break
        cap = first_day_cap if n == 0 and first_day_cap else 5
        floor = min(cap, max(min(3, math.ceil(left / days_left)), left - 5 * (days_left - 1)))
        target = remaining_load / days_left
        chunk: list[Question] = []
        load = 0.0
        while index < len(items) and len(chunk) < cap:
            weight = LOAD[items[index].difficulty]
            if len(chunk) >= floor and load + weight / 2 > target:
                break
            chunk.append(items[index])
            load += weight
            index += 1
        remaining_load -= load
        out[day] = chunk
    return out


def build(questions: list[Question], days: list[int], duration: int) -> list[Planned]:
    """Lay out the given (still to do) questions over the given day numbers."""
    study = [d for d in days if not is_review_day(d)]
    by_track: dict[str, list[Question]] = defaultdict(list)
    for q in questions:
        by_track[q.track].append(q)

    fresh_start = bool(study) and study[0] == 1
    # Day 1 takes four problems, so a full 5-a-day plan has one slot fewer.
    capacity = min(int(PER_DAY.get(duration, 4.0) * len(study)), 5 * len(study) - int(fresh_start))
    dsa = _select_dsa(by_track["dsa"], capacity)
    dsa_days = _pack(dsa, study, first_day_cap=4 if fresh_start else None)

    subjects = {slug: [q for q in by_track["cs"] if q.topic.slug == slug] for slug in CS_ROTATION}
    hr = [q for q in by_track["cs"] if q.topic.slug == "hr"]
    sql = sorted(by_track["sql"], key=lambda q: (q.priority == "Optional", q.position))
    design = [q for q in by_track["sysdesign"]]
    aiml = [q for q in by_track["aiml"]]
    core_total = sum(len(v) for v in subjects.values())
    per_core = max(1, math.ceil(core_total / len(study))) if study else 1

    plan: list[Planned] = []
    rotation = 0
    for n, day in enumerate(study):
        for q in dsa_days.get(day, []):
            plan.append(Planned(day, "dsa", q.title, q.id))

        for _ in range(len(CS_ROTATION)):
            queue = subjects[CS_ROTATION[rotation % len(CS_ROTATION)]]
            rotation += 1
            if queue:
                take = 2 if day == 1 else per_core
                chunk, queue[:] = queue[:take], queue[take:]
                for q in chunk:
                    plan.append(Planned(day, "core", f"{q.topic.name}: {q.title}", q.id))
                if day % 7 == 6 and hr:
                    q = hr.pop(0)
                    plan.append(Planned(day, "interview", f"HR practice: {q.title}", q.id))
                else:
                    prompt = chunk[0].details["interview"][0]["q"] if chunk[0].details.get("interview") else chunk[0].title
                    plan.append(Planned(day, "interview", f"Answer aloud: {prompt}"))
                break
        else:
            if hr:
                q = hr.pop(0)
                plan.append(Planned(day, "interview", f"HR practice: {q.title}", q.id))

        if day == 1:
            plan.append(Planned(day, "revision", "Revise time and space complexity basics"))
        else:
            plan.append(Planned(day, "revision", "Clear the revision queue and redo one problem from the last study day"))

        if n % 2 == 0 and sql:
            q = sql.pop(0)
            plan.append(Planned(day, "sql", q.title, q.id))
        queue = design if n % 2 else aiml
        if queue:
            q = queue.pop(0)
            plan.append(Planned(day, "advanced", f"Optional: {q.title}", q.id))

    for day in days:
        if is_review_day(day):
            for title in ("Re-solve three problems you found hardest this week",
                          "Take one timed practice test in OA Preparation",
                          "Mock interview with your study partner",
                          "Review this week's mistake notebook entries"):
                plan.append(Planned(day, "assessment", title))
    return sorted(plan, key=lambda p: p.day)


def template_days(questions: list[Question], duration: int) -> dict[int, int]:
    """question id -> recommended day in a fresh plan of the given length."""
    return {p.question_id: p.day for p in build(questions, list(range(1, duration + 1)), duration) if p.question_id}


def end_date(plan: StudyPlan) -> dt.date:
    return plan.start_date + dt.timedelta(days=plan.duration_days - 1)


def day_number(plan: StudyPlan, date: dt.date) -> int:
    return (date - plan.start_date).days + 1


def generate(db: Session, user: User, plan: StudyPlan) -> dict:
    """(Re)build untouched tasks from today (or the start date) to the target date."""
    start = max(today(), plan.start_date)
    last = max(plan.target_date, start)

    tasks = list(db.scalars(select(DailyTask).where(DailyTask.user_id == user.id)))
    timed = set(db.scalars(select(StudySession.task_id).where(
        StudySession.user_id == user.id, StudySession.task_id.is_not(None))))
    kept_questions: set[int] = set()
    for task in tasks:
        p = task.progress
        touched = task.is_custom or task.id in timed or (p is not None and (
            p.completed_at or p.notes or p.confidence or p.difficulty_experienced or p.marked_revision))
        if not touched:
            db.delete(task)
            continue
        if task.question_id:
            kept_questions.add(task.question_id)
        # Unfinished roadmap work follows the new schedule; custom tasks keep a future date.
        if (p is None or not p.completed_at) and (task.date < start or not task.is_custom):
            task.date = start

    completed = set(db.scalars(select(UserQuestionProgress.question_id).where(
        UserQuestionProgress.user_id == user.id, UserQuestionProgress.completed_at.is_not(None))))
    pool = [q for q in db.scalars(select(Question).where(
        (Question.team_id.is_(None)) | (Question.team_id == user.team.id)).order_by(Question.position, Question.id))
        if q.id not in completed and q.id not in kept_questions]

    days = list(range(day_number(plan, start), day_number(plan, last) + 1))
    planned = build(pool, days, plan.duration_days)
    for position, item in enumerate(planned):
        db.add(DailyTask(
            user_id=user.id, date=plan.start_date + dt.timedelta(days=item.day - 1), category=item.category,
            title=item.title[:400], question_id=item.question_id, position=position))
    db.flush()

    scheduled = {p.question_id for p in planned} | kept_questions | completed
    missed = [q for q in pool if q.track == "dsa" and q.priority == "Must Do" and q.id not in scheduled]
    return {"tasks_created": len(planned), "unscheduled_must_do": len(missed)}
