"""Study sessions, mistakes, notes, mock interviews, assessments, companies and calendar events."""
import datetime as dt
import random
from collections import Counter

from fastapi import APIRouter, HTTPException
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError

from app import schemas
from app.core.config import now, today
from app.core.deps import DB, Me, owned, team_member, visible_question
from app.models import (AssessmentResult, Company, CompanyApplication, DailyTask, MistakeLog, MockInterview, Note,
                        Question, QuizAttempt, QuizQuestion, RevisionSchedule, ScheduleEvent, StudySession)
from app.services import serialize

router = APIRouter()


def names(user) -> dict[int, str]:
    return {m.user_id: m.user.name for m in user.team.members}


def titles(db, ids) -> dict[int, str]:
    return dict(db.execute(select(Question.id, Question.title).where(Question.id.in_([i for i in ids if i]))).all())


# --- study sessions and timer -------------------------------------------------

@router.get("/sessions", tags=["sessions"])
def sessions(user: Me, db: DB):
    people = names(user)
    rows = db.scalars(select(StudySession).where(or_(
        StudySession.user_id == user.id,
        StudySession.user_id.in_(people) & StudySession.shared.is_(True),
    )).order_by(StudySession.started_at.desc()).limit(200))
    rows = list(rows)
    joined = set(db.scalars(select(StudySession.joined_from_id).where(StudySession.user_id == user.id)))
    running = next((r for r in rows if r.user_id == user.id and r.ended_at is None), None)
    return {"running": serialize.row(running) if running else None, "now": now(),
            "items": [{**serialize.row(r), "user": people[r.user_id], "mine": r.user_id == user.id,
                       "joined": r.id in joined} for r in rows if r.ended_at]}


@router.post("/sessions", status_code=201, tags=["sessions"])
def add_session(body: schemas.SessionIn, user: Me, db: DB):
    date = body.date or today()
    if date > today():
        raise HTTPException(422, "Study time cannot be logged in the future")
    start = dt.datetime.combine(date, now().time())
    row = StudySession(user_id=user.id, started_at=start, ended_at=start, minutes=body.minutes,
                       label=body.label, shared=body.shared)
    db.add(row)
    db.commit()
    return serialize.row(row)


@router.post("/sessions/start", status_code=201, tags=["sessions"])
def start_timer(body: schemas.TimerStart, user: Me, db: DB):
    label = body.label
    question_id = body.question_id
    if body.task_id:
        task = owned(db, DailyTask, body.task_id, user)
        question_id, label = task.question_id, label or task.title
    if question_id:
        label = label or visible_question(db, user, question_id).title
    row = StudySession(user_id=user.id, question_id=question_id, task_id=body.task_id,
                       label=label[:200], shared=body.shared)
    db.add(row)
    try:
        db.commit()
    except IntegrityError as exc:
        raise HTTPException(409, "A timer is already running. Stop it first.") from exc
    return serialize.row(row)


@router.post("/sessions/stop", tags=["sessions"])
def stop_timer(user: Me, db: DB):
    row = db.scalar(select(StudySession).where(StudySession.user_id == user.id, StudySession.ended_at.is_(None)))
    if row is None:
        raise HTTPException(409, "No timer is running")
    row.ended_at = now()
    # A forgotten timer is capped at four hours.
    row.minutes = min(max(round((row.ended_at - row.started_at).total_seconds() / 60), 1), 240)
    db.commit()
    return serialize.row(row)


@router.post("/sessions/{session_id}/join", status_code=201, tags=["sessions"])
def join_session(session_id: int, user: Me, db: DB):
    source = db.get(StudySession, session_id)
    if (source is None or not source.shared or source.ended_at is None or source.user_id == user.id
            or source.user_id not in names(user)):
        raise HTTPException(404, "Shared session not found")
    if db.scalar(select(StudySession).where(StudySession.user_id == user.id,
                                            StudySession.joined_from_id == source.id)):
        raise HTTPException(409, "You already logged this session")
    row = StudySession(user_id=user.id, started_at=source.started_at, ended_at=source.ended_at,
                       minutes=source.minutes, label=source.label, joined_from_id=source.id)
    db.add(row)
    db.commit()
    return serialize.row(row)


@router.delete("/sessions/{session_id}", status_code=204, tags=["sessions"])
def delete_session(session_id: int, user: Me, db: DB):
    db.delete(owned(db, StudySession, session_id, user))
    db.commit()


# --- mistake notebook ---------------------------------------------------------

@router.get("/mistakes", tags=["mistakes"])
def mistakes(user: Me, db: DB, search: str = "", mistake_type: str = ""):
    rows = list(db.scalars(select(MistakeLog).where(MistakeLog.user_id == user.id)
                           .order_by(MistakeLog.created_at.desc())))
    title = titles(db, [r.question_id for r in rows])
    items = [{**serialize.row(r, "user_id"), "question_title": title.get(r.question_id, "")} for r in rows]
    types = Counter(r.mistake_type for r in rows)
    patterns = Counter(r.pattern.strip().lower() for r in rows if r.pattern.strip())
    if mistake_type:
        items = [i for i in items if i["mistake_type"] == mistake_type]
    if search:
        needle = search.lower()
        items = [i for i in items if needle in " ".join(str(i[k]) for k in (
            "question_title", "mistake", "attempted", "stuck_at", "correct_approach", "pattern",
            "personal_notes")).lower()]
    return {"items": items,
            "repeated_types": [{"name": k, "count": v} for k, v in types.most_common() if v > 1],
            "weak_patterns": [{"name": k, "count": v} for k, v in patterns.most_common(8) if v > 1]}


def _check_question(db, user, question_id):
    if question_id:
        visible_question(db, user, question_id)


@router.post("/mistakes", status_code=201, tags=["mistakes"])
def add_mistake(body: schemas.MistakeIn, user: Me, db: DB):
    _check_question(db, user, body.question_id)
    row = MistakeLog(user_id=user.id, **body.model_dump())
    db.add(row)
    db.commit()
    return serialize.row(row)


@router.put("/mistakes/{item_id}", tags=["mistakes"])
def edit_mistake(item_id: int, body: schemas.MistakeIn, user: Me, db: DB):
    row = owned(db, MistakeLog, item_id, user)
    _check_question(db, user, body.question_id)
    for key, value in body.model_dump().items():
        setattr(row, key, value)
    db.commit()
    return serialize.row(row)


@router.delete("/mistakes/{item_id}", status_code=204, tags=["mistakes"])
def delete_mistake(item_id: int, user: Me, db: DB):
    db.delete(owned(db, MistakeLog, item_id, user))
    db.commit()


# --- notes and peer explanations ----------------------------------------------

@router.get("/notes", tags=["notes"])
def notes(user: Me, db: DB, search: str = ""):
    stmt = select(Note).where(Note.team_id == user.team.id, or_(Note.user_id == user.id, Note.shared.is_(True)))
    if search:
        like = f"%{search}%"
        stmt = stmt.where(or_(Note.title.ilike(like), Note.body.ilike(like)))
    rows = list(db.scalars(stmt.order_by(Note.updated_at.desc())))
    people, title = names(user), titles(db, [r.question_id for r in rows])
    return [{**serialize.row(r), "author": people.get(r.user_id, ""), "mine": r.user_id == user.id,
             "question_title": title.get(r.question_id, "")} for r in rows]


@router.post("/notes", status_code=201, tags=["notes"])
def add_note(body: schemas.NoteIn, user: Me, db: DB):
    _check_question(db, user, body.question_id)
    row = Note(user_id=user.id, team_id=user.team.id, **body.model_dump())
    db.add(row)
    db.commit()
    return serialize.row(row)


@router.put("/notes/{item_id}", tags=["notes"])
def edit_note(item_id: int, body: schemas.NoteIn, user: Me, db: DB):
    row = owned(db, Note, item_id, user)
    _check_question(db, user, body.question_id)
    for key, value in body.model_dump().items():
        setattr(row, key, value)
    db.commit()
    return serialize.row(row)


@router.delete("/notes/{item_id}", status_code=204, tags=["notes"])
def delete_note(item_id: int, user: Me, db: DB):
    db.delete(owned(db, Note, item_id, user))
    db.commit()


# --- mock interviews ----------------------------------------------------------

SCORES = ("correctness", "communication", "problem_solving", "time_complexity", "code_quality", "confidence")


@router.get("/mocks", tags=["mocks"])
def mocks(user: Me, db: DB):
    people = names(user)
    rows = db.scalars(select(MockInterview).where(
        MockInterview.candidate_id.in_(people)).order_by(MockInterview.date.desc(), MockInterview.id.desc()))
    return [{**serialize.row(r), "candidate": people[r.candidate_id],
             "interviewer": people.get(r.interviewer_id, ""),
             "editable": user.id in (r.interviewer_id, r.candidate_id)} for r in rows]


def _fill_mock(user, row: MockInterview, body: schemas.MockIn) -> None:
    team_member(user, body.interviewer_id)
    team_member(user, body.candidate_id)
    if user.id not in (body.interviewer_id, body.candidate_id):
        raise HTTPException(403, "You can only record interviews you took part in")
    if body.interviewer_id == body.candidate_id:
        raise HTTPException(422, "Interviewer and candidate must be different people")
    for key, value in body.model_dump().items():
        setattr(row, key, value)
    row.overall = round(sum(getattr(body, s) for s in SCORES) / len(SCORES), 1)


def _my_mock(db, user, item_id: int) -> MockInterview:
    row = db.get(MockInterview, item_id)
    if row is None or user.id not in (row.interviewer_id, row.candidate_id):
        raise HTTPException(404, "Not found")
    return row


@router.post("/mocks", status_code=201, tags=["mocks"])
def add_mock(body: schemas.MockIn, user: Me, db: DB):
    row = MockInterview()
    _fill_mock(user, row, body)
    db.add(row)
    db.commit()
    return serialize.row(row)


@router.put("/mocks/{item_id}", tags=["mocks"])
def edit_mock(item_id: int, body: schemas.MockIn, user: Me, db: DB):
    row = _my_mock(db, user, item_id)
    _fill_mock(user, row, body)
    db.commit()
    return serialize.row(row)


@router.delete("/mocks/{item_id}", status_code=204, tags=["mocks"])
def delete_mock(item_id: int, user: Me, db: DB):
    db.delete(_my_mock(db, user, item_id))
    db.commit()


# --- online assessments -------------------------------------------------------

GRACE_SECONDS = 30


@router.get("/quizzes", tags=["assessments"])
def quiz_categories(user: Me, db: DB):
    counts = Counter(db.scalars(select(QuizQuestion.category)))
    return [{"category": c, "questions": n} for c, n in counts.items()]


@router.post("/quizzes/start", status_code=201, tags=["assessments"])
def start_quiz(body: schemas.QuizStart, user: Me, db: DB):
    stmt = select(QuizQuestion)
    if body.category != "Mixed":
        stmt = stmt.where(QuizQuestion.category == body.category)
    pool = list(db.scalars(stmt))
    if not pool:
        raise HTTPException(404, "No questions in this category")
    chosen = random.sample(pool, min(body.count, len(pool)))
    attempt = QuizAttempt(user_id=user.id, category=body.category, question_ids=[q.id for q in chosen],
                          minutes_allowed=body.minutes)
    db.add(attempt)
    db.commit()
    return {"attempt_id": attempt.id, "minutes": body.minutes,
            "questions": [{"id": q.id, "category": q.category, "prompt": q.prompt, "options": q.options}
                          for q in chosen]}


@router.post("/quizzes/{attempt_id}/submit", tags=["assessments"])
def submit_quiz(attempt_id: int, body: schemas.QuizSubmit, user: Me, db: DB):
    attempt = owned(db, QuizAttempt, attempt_id, user)
    if attempt.submitted_at:
        raise HTTPException(409, "This test was already submitted")
    attempt.submitted_at = now()
    seconds = (attempt.submitted_at - attempt.started_at).total_seconds()
    late = seconds > attempt.minutes_allowed * 60 + GRACE_SECONDS
    by_id = {q.id: q for q in db.scalars(select(QuizQuestion).where(QuizQuestion.id.in_(attempt.question_ids)))}
    review, score, answered, wrong = [], 0, 0, Counter()
    for qid in attempt.question_ids:
        q = by_id[qid]
        chosen = body.answers.get(qid)
        correct = chosen == q.answer
        answered += chosen is not None
        score += correct
        if not correct:
            wrong[q.category] += 1
        review.append({"id": qid, "prompt": q.prompt, "options": q.options, "chosen": chosen,
                       "answer": q.answer, "explanation": q.explanation, "correct": correct})
    result = AssessmentResult(
        user_id=user.id, date=today(), category=attempt.category, source="practice",
        title=f"{attempt.category} practice test" + (" (over time)" if late else ""),
        score=score, max_score=len(review), accuracy=round(100 * score / answered, 1) if answered else 0,
        minutes_taken=max(round(seconds / 60), 1), weak_areas=", ".join(c for c, _ in wrong.most_common(3)),
        mistakes="\n".join(f"- {r['prompt']}" for r in review if not r["correct"]))
    db.add(result)
    db.commit()
    return {"score": score, "max_score": len(review), "accuracy": result.accuracy, "late": late, "review": review}


@router.get("/assessments", tags=["assessments"])
def assessments(user: Me, db: DB):
    rows = db.scalars(select(AssessmentResult).where(AssessmentResult.user_id == user.id)
                      .order_by(AssessmentResult.date.desc(), AssessmentResult.id.desc()))
    return [serialize.row(r, "user_id") for r in rows]


def _check_score(body: schemas.AssessmentIn) -> None:
    if body.score > body.max_score:
        raise HTTPException(422, "Score cannot exceed the maximum score")


@router.post("/assessments", status_code=201, tags=["assessments"])
def add_assessment(body: schemas.AssessmentIn, user: Me, db: DB):
    _check_score(body)
    row = AssessmentResult(user_id=user.id, source="external", **body.model_dump())
    db.add(row)
    db.commit()
    return serialize.row(row)


@router.put("/assessments/{item_id}", tags=["assessments"])
def edit_assessment(item_id: int, body: schemas.AssessmentIn, user: Me, db: DB):
    row = owned(db, AssessmentResult, item_id, user)
    if row.source == "practice":
        raise HTTPException(403, "Practice test scores are recorded automatically and cannot be edited")
    _check_score(body)
    for key, value in body.model_dump().items():
        setattr(row, key, value)
    db.commit()
    return serialize.row(row)


@router.delete("/assessments/{item_id}", status_code=204, tags=["assessments"])
def delete_assessment(item_id: int, user: Me, db: DB):
    db.delete(owned(db, AssessmentResult, item_id, user))
    db.commit()


# --- companies ----------------------------------------------------------------

def _company(db, user, company_id: int) -> Company:
    company = db.get(Company, company_id)
    if company is None or company.team_id not in (None, user.team.id):
        raise HTTPException(404, "Company not found")
    return company


@router.get("/companies", tags=["companies"])
def companies(user: Me, db: DB):
    apps = {a.company_id: a for a in db.scalars(select(CompanyApplication).where(
        CompanyApplication.user_id == user.id))}
    people = names(user)
    team_apps = list(db.scalars(select(CompanyApplication).where(CompanyApplication.user_id.in_(people))))
    rows = db.scalars(select(Company).where(or_(Company.team_id.is_(None), Company.team_id == user.team.id))
                      .order_by(Company.name))
    return [{**serialize.row(c, "team_id"), "custom": c.team_id is not None,
             "application": serialize.row(apps[c.id], "user_id") if c.id in apps else None,
             "team_status": [{"name": people[a.user_id], "status": a.status}
                             for a in team_apps if a.company_id == c.id and a.user_id != user.id]}
            for c in rows]


@router.post("/companies", status_code=201, tags=["companies"])
def add_company(body: schemas.CompanyIn, user: Me, db: DB):
    exists = db.scalar(select(Company).where(
        or_(Company.team_id.is_(None), Company.team_id == user.team.id), Company.name.ilike(body.name)))
    if exists:
        raise HTTPException(409, "That company is already listed")
    row = Company(name=body.name, category=body.category, careers_url=str(body.careers_url),
                  profile={}, team_id=user.team.id)
    db.add(row)
    db.commit()
    return serialize.row(row)


@router.delete("/companies/{company_id}", status_code=204, tags=["companies"])
def delete_company(company_id: int, user: Me, db: DB):
    company = _company(db, user, company_id)
    if company.team_id is None:
        raise HTTPException(403, "Built-in companies cannot be deleted")
    db.delete(company)
    db.commit()


@router.put("/companies/{company_id}/application", tags=["companies"])
def save_application(company_id: int, body: schemas.ApplicationIn, user: Me, db: DB):
    _company(db, user, company_id)
    row = db.scalar(select(CompanyApplication).where(
        CompanyApplication.user_id == user.id, CompanyApplication.company_id == company_id))
    if row is None:
        row = CompanyApplication(user_id=user.id, company_id=company_id)
        db.add(row)
    for key, value in body.model_dump().items():
        setattr(row, key, str(value) if key == "verified_source" else value)
    db.commit()
    return serialize.row(row, "user_id")


# --- calendar -----------------------------------------------------------------

def _event_filter(user):
    return (ScheduleEvent.team_id == user.team.id) & or_(
        ScheduleEvent.user_id == user.id, ScheduleEvent.shared.is_(True))


@router.get("/calendar", tags=["calendar"])
def calendar(start: dt.date, end: dt.date, user: Me, db: DB):
    if end < start or (end - start).days > 100:
        raise HTTPException(422, "Choose a range of at most 100 days")
    people = names(user)
    events = [{**serialize.row(e), "owner": people.get(e.user_id, ""), "mine": e.user_id == user.id}
              for e in db.scalars(select(ScheduleEvent).where(
                  _event_filter(user), ScheduleEvent.date.between(start, end))
                  .order_by(ScheduleEvent.date, ScheduleEvent.time))]
    days: dict[str, dict] = {}

    def day(d):
        return days.setdefault(d.isoformat(), {"tasks": 0, "done": 0, "revisions": 0, "company": []})

    for t in db.scalars(select(DailyTask).where(DailyTask.user_id == user.id, DailyTask.date.between(start, end))):
        day(t.date)["tasks"] += 1
        day(t.date)["done"] += bool(t.progress and t.progress.completed_at)
    for due in db.scalars(select(RevisionSchedule.due_date).where(
            RevisionSchedule.user_id == user.id, RevisionSchedule.status == "pending",
            RevisionSchedule.due_date.between(start, end))):
        day(due)["revisions"] += 1
    for app_, name in db.execute(select(CompanyApplication, Company.name).join(
            Company, Company.id == CompanyApplication.company_id).where(CompanyApplication.user_id == user.id)):
        for date, label in ((app_.assessment_date, "assessment"), (app_.interview_date, "interview")):
            if date and start <= date <= end:
                day(date)["company"].append(f"{name} {label}")
    return {"events": events, "days": days}


def _fill_event(db, user, row: ScheduleEvent, body: schemas.EventIn) -> None:
    if body.company_id:
        _company(db, user, body.company_id)
    for key, value in body.model_dump().items():
        setattr(row, key, value)


@router.post("/events", status_code=201, tags=["calendar"])
def add_event(body: schemas.EventIn, user: Me, db: DB):
    row = ScheduleEvent(user_id=user.id, team_id=user.team.id)
    _fill_event(db, user, row, body)
    db.add(row)
    db.commit()
    return serialize.row(row)


@router.put("/events/{item_id}", tags=["calendar"])
def edit_event(item_id: int, body: schemas.EventIn, user: Me, db: DB):
    row = owned(db, ScheduleEvent, item_id, user)
    _fill_event(db, user, row, body)
    db.commit()
    return serialize.row(row)


@router.delete("/events/{item_id}", status_code=204, tags=["calendar"])
def delete_event(item_id: int, user: Me, db: DB):
    db.delete(owned(db, ScheduleEvent, item_id, user))
    db.commit()
