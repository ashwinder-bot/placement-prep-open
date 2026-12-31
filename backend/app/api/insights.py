"""Dashboard, analytics, readiness, team comparison, notifications and CSV export."""
import csv
import datetime as dt
import io

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from sqlalchemy import select

from app import schemas
from app.api.plan import day_tasks, get_plan, plan_out
from app.core.config import today
from app.core.deps import DB, Me, team_member
from app.models import (Company, CompanyApplication, DailyTask, Question, RevisionSchedule, ScheduleEvent,
                        UserQuestionProgress)
from app.services import planner, scoring, serialize
from app.services.stats import CORE_TRACKS, Stats, questions_for

router = APIRouter(tags=["insights"])
SIDE_BY_SIDE = 6


def _upcoming(db, user, days: int) -> list[dict]:
    end = today() + dt.timedelta(days=days)
    out = [{"date": e.date, "kind": e.kind, "title": e.title} for e in db.scalars(select(ScheduleEvent).where(
        ScheduleEvent.team_id == user.team.id, (ScheduleEvent.user_id == user.id) | ScheduleEvent.shared.is_(True),
        ScheduleEvent.date.between(today(), end), ScheduleEvent.done.is_(False),
        ScheduleEvent.kind.in_(["assessment", "interview", "deadline"])))]
    for app_, name in db.execute(select(CompanyApplication, Company.name).join(
            Company, Company.id == CompanyApplication.company_id).where(CompanyApplication.user_id == user.id)):
        for date, kind in ((app_.assessment_date, "assessment"), (app_.interview_date, "interview")):
            if date and today() <= date <= end:
                out.append({"date": date, "kind": kind, "title": f"{name} {kind}"})
    return sorted(out, key=lambda e: e["date"])


def _next_task(stats: Stats, tasks: list[dict]) -> dict | None:
    due = stats.db.scalar(select(RevisionSchedule.question_id).where(
        RevisionSchedule.user_id == stats.user.id, RevisionSchedule.status == "pending",
        RevisionSchedule.due_date <= today()).order_by(RevisionSchedule.due_date).limit(1))
    if due and due in stats.by_id:
        return {"question_id": due, "title": stats.by_id[due].title, "reason": "Revision is due"}
    for task in tasks:
        if not task["completed"] and task["question_id"]:
            return {"question_id": task["question_id"], "title": task["title"], "reason": "On today's plan"}
    for q in stats.questions:
        if q.track == "dsa" and q.priority == "Must Do" and not stats.snap.done(q):
            return {"question_id": q.id, "title": q.title, "reason": "Next Must Do on the roadmap"}
    return None


def _timeline(stats: Stats) -> list[dict]:
    events = [{"at": when, "type": "completed", "label": q.title} for when, q in stats.completed]
    events += [{"at": a.created_at, "type": "revision", "label": stats.by_id[a.question_id].title}
               for a in stats.attempts if a.question_id in stats.by_id]
    events += [{"at": s.started_at, "type": "session", "label": f"{s.minutes} min - {s.label or 'study'}"}
               for s in stats.sessions]
    return sorted(events, key=lambda e: e["at"], reverse=True)[:15]


@router.get("/dashboard")
def dashboard(user: Me, db: DB):
    questions = questions_for(db, user)
    # A small group is shown side by side; a larger one uses the leaderboard page instead.
    size = len(user.team.members)
    shown = [m.user for m in user.team.members] if size <= SIDE_BY_SIDE else [user]
    people = [Stats(db, m, questions) for m in shown]
    mine = next(s for s in people if s.user.id == user.id)
    plan = get_plan(db, user.id)
    tasks = day_tasks(db, user.id, max(today(), plan.start_date))
    topics = mine.snap.topic_stats()
    upcoming_revision = [
        {"question_id": qid, "title": mine.by_id[qid].title, "due_date": due}
        for qid, due in db.execute(select(RevisionSchedule.question_id, RevisionSchedule.due_date).where(
            RevisionSchedule.user_id == user.id, RevisionSchedule.status == "pending")
            .order_by(RevisionSchedule.due_date).limit(8)) if qid in mine.by_id]
    activity = mine.activity()
    result = {
        "plan": plan_out(plan), "areas": CORE_TRACKS, "me": mine.summary(),
        "members": [s.summary() for s in people], "group_size": size,
        "today_tasks": tasks, "due_revisions": mine.due_count(), "upcoming_revision": upcoming_revision,
        "weak_topics": scoring.weak_topics(topics),
        "topic_chart": [{"topic": t["topic"], "completion": t["completion"], "mastery": t["mastery"]}
                        for t in topics if t["track"] == "dsa"],
        "weekly_chart": mine.series(14),
        "heatmap": [{"date": d, "count": activity[d]} for d in
                    (today() - dt.timedelta(days=i) for i in range(125, -1, -1))],
        "timeline": _timeline(mine), "upcoming": _upcoming(db, user, 30),
        "next_task": _next_task(mine, tasks),
    }
    db.commit()  # persists today's readiness snapshots
    return result


@router.get("/readiness")
def readiness(user: Me, db: DB, member_id: int | None = None):
    member = team_member(user, member_id)
    stats = Stats(db, member, questions_for(db, user))
    data = scoring.readiness(stats.snap)
    data["next_task"] = _next_task(stats, day_tasks(db, member.id, today()))
    db.commit()
    return data


@router.get("/analytics")
def analytics(user: Me, db: DB, days: int = 30, member_id: int | None = None):
    member = team_member(user, member_id)
    stats = Stats(db, member, questions_for(db, user))
    weekly = []
    series = stats.series(84)
    for i in range(0, 84, 7):
        chunk = series[i:i + 7]
        weekly.append({"week": chunk[0]["date"], "hours": round(sum(d["minutes"] for d in chunk) / 60, 1),
                       "solved": sum(d["solved"] for d in chunk), "revised": sum(d["revised"] for d in chunk)})
    return {
        "daily": stats.series(min(max(days, 7), 180)), "weekly": weekly, "topics": stats.snap.topic_stats(),
        "solved": stats.solved(), "completion": stats.completion(),
        "assessments": [{"date": r.date, "percent": round(100 * r.score / r.max_score, 1), "title": r.title}
                        for r in reversed(stats.snap.assessments)],
        "mocks": [{"date": m.date, "overall": m.overall, "area": m.area} for m in reversed(stats.snap.mocks)],
    }


@router.get("/team")
def team(user: Me, db: DB):
    t = user.team
    return {"id": t.id, "name": t.name, "invite_code": t.invite_code,
            "weekly_question_target": t.weekly_question_target, "weekly_hours_target": t.weekly_hours_target,
            "weights": t.weights, "weight_labels": scoring.LABELS, "revision_intervals": t.revision_intervals,
            "members": [{"id": m.user_id, "name": m.user.name,
                         "preferred_language": m.user.preferred_language} for m in t.members]}


@router.patch("/team")
def update_team(body: schemas.TeamUpdate, user: Me, db: DB):
    t = user.team
    data = body.model_dump(exclude_unset=True, exclude_none=True)
    weights = data.get("weights")
    if weights is not None:
        if set(weights) != set(scoring.DEFAULT_WEIGHTS) or any(v < 0 or v > 100 for v in weights.values()) \
                or not sum(weights.values()):
            raise HTTPException(422, "Provide every component with a weight from 0 to 100")
    for key, value in data.items():
        setattr(t, key, value)
    db.commit()
    return team(user, db)


@router.get("/team/compare")
def compare(user: Me, db: DB):
    questions = questions_for(db, user)
    people = [Stats(db, m.user, questions) for m in user.team.members]
    coding = [q for q in questions if q.track in ("dsa", "sql")]
    solvers = [{s.user.id for s in people if s.snap.done(q)} for q in coding]
    topic_rows: dict[int, dict] = {}
    for s in people:
        for t in s.snap.topic_stats():
            row = topic_rows.setdefault(t["topic_id"], {"topic": t["topic"], "track": t["track"], "values": {}})
            row["values"][s.user.id] = {"completion": t["completion"], "mastery": t["mastery"]}
    since = today() - dt.timedelta(days=6)
    members = []
    for s in people:
        members.append({**s.summary(), "points": s.points(), "week_points": s.points(since),
                        "due_revisions": s.due_count(),
                        "solved_only": sum(1 for x in solvers if x == {s.user.id})})
    result = {
        "members": members,
        "combined": {
            "solved_by_all": sum(1 for x in solvers if len(people) > 1 and len(x) == len(people)),
            "solved_by_any": sum(1 for x in solvers if x),
            "pending": sum(1 for x in solvers if not x), "total": len(coding),
            "week_solved": sum(m["week"]["solved"] for m in members),
            "week_hours": round(sum(m["week"]["minutes"] for m in members) / 60, 1),
        },
        "targets": {"questions": user.team.weekly_question_target, "hours": user.team.weekly_hours_target},
        "topics": list(topic_rows.values()),
        "leaderboard": sorted(({"id": m["id"], "name": m["name"], "points": m["points"],
                                "week_points": m["week_points"], "streak": m["streak"],
                                "week_solved": m["week"]["solved"]} for m in members),
                              key=lambda m: (-m["week_points"], -m["points"], m["name"].lower())),
    }
    db.commit()
    return result


@router.get("/notifications")
def notifications(user: Me, db: DB):
    plan = get_plan(db, user.id)
    out = []
    due = len(set(db.scalars(select(RevisionSchedule.question_id).where(
        RevisionSchedule.user_id == user.id, RevisionSchedule.status == "pending",
        RevisionSchedule.due_date <= today()))))
    if due:
        out.append({"kind": "revision", "text": f"{due} revision(s) due", "link": "/revision"})
    overdue = sum(1 for t in db.scalars(select(DailyTask).where(
        DailyTask.user_id == user.id, DailyTask.date < today(),
        DailyTask.category.in_(["dsa", "core", "sql", "custom"])))
        if not (t.progress and t.progress.completed_at))
    if overdue:
        out.append({"kind": "overdue", "text": f"{overdue} planned task(s) overdue", "link": "/today"})
    for e in _upcoming(db, user, 7):
        out.append({"kind": e["kind"], "text": f"{e['title']} on {e['date']:%d %b}", "link": "/calendar"})
    if 0 < (plan.start_date - today()).days:
        out.append({"kind": "plan", "text": f"Your plan starts on {plan.start_date:%d %b %Y}", "link": "/settings"})
    return out


def _safe(value) -> str:
    """Stop spreadsheet programs from treating user text as a formula."""
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


def _csv(filename: str, header: list[str], rows) -> Response:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(header)
    writer.writerows([[_safe(v) for v in row] for row in rows])
    return Response(buffer.getvalue(), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="{filename}"'})


@router.get("/export/progress.csv")
def export_progress(user: Me, db: DB):
    progress = {p.question_id: p for p in db.scalars(select(UserQuestionProgress).where(
        UserQuestionProgress.user_id == user.id))}
    minutes = Stats(db, user, []).sessions

    def rows():
        for q in questions_for(db, user):
            p = serialize.progress(progress.get(q.id))
            yield [q.code, q.title, q.track, q.topic.name, q.difficulty, q.priority, q.url, p["status"],
                   p["outcome"], p["confidence"], p["completed_at"],
                   sum(s.minutes for s in minutes if s.question_id == q.id), p["notes"]]

    return _csv("progress.csv", ["id", "title", "track", "topic", "difficulty", "priority", "url", "status",
                                 "outcome", "confidence", "completed_at", "minutes", "notes"], rows())


@router.get("/export/roadmap.csv")
def export_roadmap(user: Me, db: DB):
    plan = get_plan(db, user.id)
    urls = dict(db.execute(select(Question.id, Question.url)).all())
    tasks = db.scalars(select(DailyTask).where(DailyTask.user_id == user.id)
                       .order_by(DailyTask.date, DailyTask.position))
    return _csv("roadmap.csv", ["day", "date", "category", "task", "url", "completed"], (
        [planner.day_number(plan, t.date), t.date, t.category, t.title, urls.get(t.question_id, ""),
         "yes" if t.progress and t.progress.completed_at else "no"] for t in tasks))
