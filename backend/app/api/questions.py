"""Question bank, topics, per-student progress and revision."""
import datetime as dt
from collections import defaultdict

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import func, or_, select

from app import schemas
from app.api.plan import get_plan
from app.core.config import today
from app.core.deps import DB, Me, team_member, visible_question
from app.models import (Company, DailyTask, MistakeLog, Note, Question, QuestionCompany, QuestionPattern,
                        RevisionAttempt, RevisionSchedule, Subtopic, Topic, UserQuestionProgress)
from app.services import planner, progress, revision, serialize, time_tracking

router = APIRouter(tags=["questions"])


def visible(user):
    return or_(Question.team_id.is_(None), Question.team_id == user.team.id)


@router.get("/topics")
def topics(user: Me, db: DB, track: schemas.Track | None = None):
    stmt = select(Topic).where(or_(Topic.team_id.is_(None), Topic.team_id == user.team.id))
    if track:
        stmt = stmt.where(Topic.track == track)
    subs = defaultdict(list)
    for s in db.scalars(select(Subtopic).order_by(Subtopic.position)):
        subs[s.topic_id].append(s.name)
    return [{"id": t.id, "name": t.name, "track": t.track, "subtopics": subs[t.id],
             "custom": t.team_id is not None} for t in db.scalars(stmt.order_by(Topic.track, Topic.position))]


@router.post("/topics", status_code=201)
def create_topic(body: schemas.TopicIn, user: Me, db: DB):
    key = f"team{user.team.id}:{body.track}:{body.name.lower()}"
    if db.scalar(select(Topic).where(Topic.key == key)):
        raise HTTPException(409, "That topic already exists")
    position = db.scalar(select(func.count()).select_from(Topic).where(Topic.track == body.track))
    topic = Topic(key=key, track=body.track, slug=body.name.lower()[:80], name=body.name,
                  position=position, team_id=user.team.id)
    db.add(topic)
    db.commit()
    return {"id": topic.id, "name": topic.name, "track": topic.track}


@router.get("/questions")
def list_questions(
    user: Me, db: DB, track: schemas.Track | None = None, topic_id: int | None = None,
    subtopic: str | None = None, difficulty: schemas.Difficulty | None = None,
    priority: schemas.Priority | None = None, status: schemas.Status | None = None,
    revision_state: str | None = None, day: int | None = None, company_id: int | None = None,
    member_id: int | None = None, search: str = "", sort: str = "roadmap",
    page: int = Query(1, ge=1), page_size: int = Query(30, ge=1, le=200),
):
    """`member_id` chooses whose status the status/revision filters refer to."""
    member = team_member(user, member_id)
    stmt = select(Question).where(visible(user))
    if track:
        stmt = stmt.where(Question.track == track)
    if topic_id:
        stmt = stmt.where(Question.topic_id == topic_id)
    if subtopic:
        stmt = stmt.where(Question.subtopic_id.in_(select(Subtopic.id).where(Subtopic.name == subtopic)))
    if difficulty:
        stmt = stmt.where(Question.difficulty == difficulty)
    if priority:
        stmt = stmt.where(Question.priority == priority)
    if search:
        like = f"%{search.strip()}%"
        clauses = [Question.title.ilike(like), Question.code.ilike(like),
                   Question.pattern_id.in_(select(QuestionPattern.id).where(QuestionPattern.name.ilike(like)))]
        if search.strip().isdigit():
            clauses.append(Question.lc_number == int(search))
        stmt = stmt.where(or_(*clauses))
    items = list(db.scalars(stmt.order_by(Question.position, Question.id)))

    if company_id:
        company = db.get(Company, company_id)
        if company is None or company.team_id not in (None, user.team.id):
            raise HTTPException(404, "Company not found")
        tagged = set(db.scalars(select(QuestionCompany.question_id).where(
            QuestionCompany.team_id == user.team.id, QuestionCompany.company_id == company_id)))
        focus = [f.strip() for f in company.profile.get("dsa", "").split(";")]
        items = [q for q in items if q.id in tagged or (q.topic.name in focus and q.priority == "Must Do")]

    member_ids = [m.user_id for m in user.team.members]
    all_progress = defaultdict(dict)
    for p in db.scalars(select(UserQuestionProgress).where(UserQuestionProgress.user_id.in_(member_ids))):
        all_progress[p.user_id][p.question_id] = p
    schedules = defaultdict(list)
    for r in db.scalars(select(RevisionSchedule).where(RevisionSchedule.user_id == member.id)):
        schedules[r.question_id].append(r)
    state = {q.id: serialize.revision_state(schedules[q.id], all_progress[member.id].get(q.id), today())
             for q in items}

    if status:
        items = [q for q in items
                 if serialize.progress(all_progress[member.id].get(q.id))["status"] == status]
    if revision_state:
        items = [q for q in items if state[q.id] == revision_state]

    plan = get_plan(db, member.id)
    scheduled: dict[int, int] = {}
    for qid, date in db.execute(select(DailyTask.question_id, DailyTask.date).where(
            DailyTask.user_id == member.id, DailyTask.question_id.is_not(None)).order_by(DailyTask.date.desc())):
        scheduled[qid] = planner.day_number(plan, date)
    if day is not None:
        items = [q for q in items if scheduled.get(q.id) == day]

    order = {"Easy": 0, "Medium": 1, "Hard": 2}
    priority_order = {"Must Do": 0, "Important": 1, "Optional": 2}
    keys = {
        "title": lambda q: q.title.lower(),
        "difficulty": lambda q: (order[q.difficulty], q.position),
        "priority": lambda q: (priority_order[q.priority], q.position),
        "number": lambda q: (q.lc_number is None, q.lc_number or 0),
        "day": lambda q: (scheduled.get(q.id) is None, scheduled.get(q.id) or 0),
    }
    if sort in keys:
        items.sort(key=keys[sort])

    total = len(items)
    done = sum(1 for q in items if (p := all_progress[member.id].get(q.id)) and p.completed_at)
    out = []
    for q in items[(page - 1) * page_size: page * page_size]:
        data = serialize.question(q, details=q.kind in ("concept", "design"))
        data["progress"] = serialize.progress(all_progress[member.id].get(q.id))
        data["revision_state"] = state[q.id]
        data["day"] = scheduled.get(q.id)
        data["members"] = {uid: serialize.progress(all_progress[uid].get(q.id))["status"] for uid in member_ids}
        out.append(data)
    return {"items": out, "total": total, "done": done, "page": page, "page_size": page_size}


def detail(db, user, q: Question) -> dict:
    p = db.scalar(select(UserQuestionProgress).where(
        UserQuestionProgress.user_id == user.id, UserQuestionProgress.question_id == q.id))
    rows = list(db.scalars(select(RevisionSchedule).where(
        RevisionSchedule.user_id == user.id, RevisionSchedule.question_id == q.id)
        .order_by(RevisionSchedule.due_date)))
    attempts = db.scalars(select(RevisionAttempt).where(
        RevisionAttempt.user_id == user.id, RevisionAttempt.question_id == q.id)
        .order_by(RevisionAttempt.created_at.desc()))
    names = {m.user_id: m.user.name for m in user.team.members}
    member_rows = {r.user_id: r for r in db.scalars(select(UserQuestionProgress).where(
        UserQuestionProgress.question_id == q.id, UserQuestionProgress.user_id.in_(names)))}
    notes = db.scalars(select(Note).where(
        Note.question_id == q.id, Note.team_id == user.team.id,
        or_(Note.user_id == user.id, Note.shared.is_(True))).order_by(Note.updated_at.desc()))
    mistakes = db.scalars(select(MistakeLog).where(
        MistakeLog.user_id == user.id, MistakeLog.question_id == q.id).order_by(MistakeLog.created_at.desc()))
    tags = list(db.scalars(select(QuestionCompany.company_id).where(
        QuestionCompany.team_id == user.team.id, QuestionCompany.question_id == q.id)))
    return {
        **serialize.question(q, details=True),
        "progress": serialize.progress(p),
        "time_spent": serialize.question_minutes(db, user.id, q.id),
        "revision_state": serialize.revision_state(rows, p, today()),
        "schedule": [{"due_date": r.due_date, "status": r.status, "interval_days": r.interval_days} for r in rows],
        "attempts": [serialize.row(a, "user_id", "question_id") for a in attempts],
        "members": [{"id": uid, "name": name,
                     "status": member_rows[uid].status if uid in member_rows else "not_started"}
                    for uid, name in names.items()],
        "notes": [{**serialize.row(n), "author": names.get(n.user_id, "")} for n in notes],
        "mistakes": [serialize.row(m, "user_id") for m in mistakes],
        "company_ids": tags,
    }


@router.get("/questions/{question_id}")
def read_question(question_id: int, user: Me, db: DB):
    return detail(db, user, visible_question(db, user, question_id))


@router.patch("/questions/{question_id}/progress")
def update_progress(question_id: int, body: schemas.ProgressUpdate, user: Me, db: DB):
    q = visible_question(db, user, question_id)
    changes = body.model_dump(exclude_unset=True)
    minutes = changes.pop("time_spent", None)
    if changes:
        progress.update(db, user, q, changes)
    if minutes is not None:
        time_tracking.set_total(db, user.id, minutes, q.title, question_id=q.id)
    db.commit()
    return detail(db, user, q)


def _apply_custom(db, user, q: Question, body: schemas.QuestionIn) -> None:
    topic = db.get(Topic, body.topic_id)
    if topic is None or topic.team_id not in (None, user.team.id):
        raise HTTPException(404, "Topic not found")
    sub = db.scalar(select(Subtopic).where(Subtopic.topic_id == topic.id, Subtopic.name == body.subtopic))
    if sub is None:
        sub = Subtopic(topic_id=topic.id, name=body.subtopic, position=999)
        db.add(sub)
    pattern = None
    if body.pattern:
        pattern = db.scalar(select(QuestionPattern).where(QuestionPattern.name == body.pattern))
        if pattern is None:
            pattern = QuestionPattern(name=body.pattern)
    q.topic, q.subtopic, q.pattern, q.track = topic, sub, pattern, topic.track
    q.kind = {"dsa": "coding", "sql": "sql"}.get(topic.track, "concept")
    q.title, q.difficulty, q.priority = body.title, body.difficulty, body.priority
    q.url, q.hint, q.source = str(body.url), body.hint, "Custom"


@router.post("/questions", status_code=201)
def create_question(body: schemas.QuestionIn, user: Me, db: DB):
    q = Question(code="", team_id=user.team.id, position=1_000_000, details={})
    with db.no_autoflush:
        _apply_custom(db, user, q, body)
    q.code = f"TMP-{user.id}-{dt.datetime.now().timestamp()}"
    db.add(q)
    db.flush()
    q.code = f"CUSTOM-{q.id}"
    db.commit()
    return detail(db, user, q)


def _custom(db, user, question_id: int) -> Question:
    q = visible_question(db, user, question_id)
    if q.team_id != user.team.id:
        raise HTTPException(403, "Built-in questions cannot be changed")
    return q


@router.put("/questions/{question_id}")
def edit_question(question_id: int, body: schemas.QuestionIn, user: Me, db: DB):
    q = _custom(db, user, question_id)
    _apply_custom(db, user, q, body)
    db.commit()
    return detail(db, user, q)


@router.delete("/questions/{question_id}", status_code=204)
def delete_question(question_id: int, user: Me, db: DB):
    db.delete(_custom(db, user, question_id))
    db.commit()


@router.put("/questions/{question_id}/companies/{company_id}")
def toggle_company_tag(question_id: int, company_id: int, user: Me, db: DB):
    visible_question(db, user, question_id)
    company = db.get(Company, company_id)
    if company is None or company.team_id not in (None, user.team.id):
        raise HTTPException(404, "Company not found")
    tag = db.scalar(select(QuestionCompany).where(
        QuestionCompany.team_id == user.team.id, QuestionCompany.question_id == question_id,
        QuestionCompany.company_id == company_id))
    if tag:
        db.delete(tag)
    else:
        db.add(QuestionCompany(team_id=user.team.id, question_id=question_id, company_id=company_id))
    db.commit()
    return {"tagged": tag is None}


@router.get("/revisions")
def revisions(user: Me, db: DB):
    rows = db.scalars(select(RevisionSchedule).where(
        RevisionSchedule.user_id == user.id, RevisionSchedule.status == "pending")
        .order_by(RevisionSchedule.due_date))
    first: dict[int, RevisionSchedule] = {}
    for r in rows:
        first.setdefault(r.question_id, r)
    questions = {q.id: q for q in db.scalars(select(Question).where(Question.id.in_(first)))}
    prog = {p.question_id: p for p in db.scalars(select(UserQuestionProgress).where(
        UserQuestionProgress.user_id == user.id, UserQuestionProgress.question_id.in_(first)))}

    def item(r):
        p = prog.get(r.question_id)
        return {"question": serialize.question(questions[r.question_id]), "due_date": r.due_date,
                "interval_days": r.interval_days, "progress": serialize.progress(p),
                "struggle": (p.status == "needs_practice", -p.confidence) if p else (False, 0)}

    due = [item(r) for r in first.values() if r.due_date <= today()]
    due.sort(key=lambda i: (not i["struggle"][0], -i["struggle"][1], i["due_date"]))
    upcoming = [item(r) for r in first.values() if r.due_date > today()]
    history = db.execute(select(RevisionAttempt, Question.title).join(Question, Question.id == RevisionAttempt.question_id)
                         .where(RevisionAttempt.user_id == user.id)
                         .order_by(RevisionAttempt.created_at.desc()).limit(100)).all()
    return {"due": due, "upcoming": upcoming[:100],
            "history": [{**serialize.row(a, "user_id"), "title": title} for a, title in history]}


@router.post("/revisions/{question_id}/attempt")
def attempt(question_id: int, body: schemas.AttemptIn, user: Me, db: DB):
    q = visible_question(db, user, question_id)
    row = progress.get_or_create(db, user.id, q.id)
    if row.completed_at is None:
        raise HTTPException(409, "Complete the question before recording a revision")
    revision.record_attempt(db, user, row, body.outcome, body.confidence)
    db.commit()
    return detail(db, user, q)
