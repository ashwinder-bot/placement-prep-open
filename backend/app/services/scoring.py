"""Transparent readiness score. It measures preparation, not the chance of being placed."""
import datetime as dt
from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import today
from app.models import (AssessmentResult, MockInterview, Question, ReadinessSnapshot, RevisionAttempt, User,
                        UserQuestionProgress)
from app.services.revision import SUCCESS

DEFAULT_WEIGHTS = {"dsa": 35, "core_cs": 20, "sql_dbms": 10, "system_design": 10, "ai_ml": 10, "oa": 10, "mock": 5}
LABELS = {"dsa": "DSA", "core_cs": "Core CS", "sql_dbms": "SQL and DBMS", "system_design": "System Design",
          "ai_ml": "AI/ML", "oa": "OA performance", "mock": "Mock interviews"}
PRIORITY_WEIGHT = {"Must Do": 3.0, "Important": 2.0, "Optional": 0.5}
OUTCOME_FACTOR = {"independent": 1.0, "hint": 0.85, "solution": 0.65, "need_practice": 0.5, "mastered": 1.0}


def mastery(progress: UserQuestionProgress | None, successful_revisions: int) -> float:
    """0..1. Ticking a box alone is worth at most about a third."""
    if progress is None or progress.completed_at is None:
        return 0.0
    value = 0.35 + 0.25 * progress.confidence / 5 + 0.40 * min(successful_revisions / 3, 1)
    value *= OUTCOME_FACTOR.get(progress.outcome, 0.9)
    return max(value, 0.95) if progress.mastered else value


def component_of(q: Question) -> str | None:
    if q.track == "sql" or (q.track == "cs" and q.topic.slug == "dbms"):
        return "sql_dbms"
    if q.track == "cs":
        return None if q.topic.slug == "hr" else "core_cs"
    return {"dsa": "dsa", "sysdesign": "system_design", "aiml": "ai_ml"}.get(q.track)


class Snapshot:
    """Everything needed to score one student, loaded once."""

    def __init__(self, db: Session, user: User, questions: list[Question]):
        self.db, self.user, self.questions = db, user, questions
        self.progress = {p.question_id: p for p in db.scalars(
            select(UserQuestionProgress).where(UserQuestionProgress.user_id == user.id))}
        self.successes: dict[int, int] = defaultdict(int)
        for a in db.scalars(select(RevisionAttempt).where(RevisionAttempt.user_id == user.id)):
            if a.outcome in SUCCESS:
                self.successes[a.question_id] += 1
        self.assessments = list(db.scalars(select(AssessmentResult).where(
            AssessmentResult.user_id == user.id).order_by(AssessmentResult.date.desc(), AssessmentResult.id.desc())))
        self.mocks = list(db.scalars(select(MockInterview).where(
            MockInterview.candidate_id == user.id).order_by(MockInterview.date.desc(), MockInterview.id.desc())))

    def mastery_of(self, q: Question) -> float:
        return mastery(self.progress.get(q.id), self.successes.get(q.id, 0))

    def done(self, q: Question) -> bool:
        p = self.progress.get(q.id)
        return p is not None and p.completed_at is not None

    def components(self) -> dict[str, float]:
        totals: dict[str, list[float]] = defaultdict(lambda: [0.0, 0.0])
        for q in self.questions:
            name = component_of(q)
            if name:
                weight = PRIORITY_WEIGHT[q.priority]
                totals[name][0] += weight * self.mastery_of(q)
                totals[name][1] += weight
        out = {k: (100 * a / b if b else 0.0) for k, (a, b) in totals.items()}
        # Three results are needed before OA or mock performance counts in full.
        recent = self.assessments[:5]
        out["oa"] = (100 * sum(r.score / r.max_score for r in recent) / len(recent) * min(len(recent) / 3, 1)
                     if recent else 0.0)
        mocks = self.mocks[:5]
        out["mock"] = (10 * sum(m.overall for m in mocks) / len(mocks) * min(len(mocks) / 3, 1) if mocks else 0.0)
        return {k: round(out.get(k, 0.0), 1) for k in DEFAULT_WEIGHTS}

    def overall(self, components: dict[str, float]) -> float:
        weights = self.user.team.weights
        total = sum(weights.values()) or 1
        return round(sum(components[k] * weights.get(k, 0) for k in components) / total, 1)

    def topic_stats(self) -> list[dict]:
        stats: dict[int, dict] = {}
        for q in self.questions:
            s = stats.setdefault(q.topic_id, {
                "topic_id": q.topic_id, "topic": q.topic.name, "track": q.track, "total": 0, "done": 0,
                "mastery": 0.0, "confidence": 0, "needs_practice": 0, "order": q.position})
            s["total"] += 1
            s["mastery"] += self.mastery_of(q)
            if self.done(q):
                p = self.progress[q.id]
                s["done"] += 1
                s["confidence"] += p.confidence
                s["needs_practice"] += p.status == "needs_practice"
        for s in stats.values():
            s["mastery"] = round(100 * s["mastery"] / s["total"], 1)
            s["completion"] = round(100 * s["done"] / s["total"], 1)
            s["confidence"] = round(s["confidence"] / s["done"], 1) if s["done"] else 0
        return sorted(stats.values(), key=lambda s: s["order"])


def weak_topics(stats: list[dict]) -> list[dict]:
    """Started topics where the student reports low confidence or needs more practice."""
    weak = [s for s in stats if s["done"] and (s["confidence"] < 3 or s["needs_practice"])]
    return sorted(weak, key=lambda s: (s["confidence"], -s["needs_practice"]))[:5]


def readiness(snapshot: Snapshot) -> dict:
    """Score plus explanation. Also stores today's value so improvement can be shown."""
    db, user = snapshot.db, snapshot.user
    components = snapshot.components()
    overall = snapshot.overall(components)
    row = db.scalar(select(ReadinessSnapshot).where(
        ReadinessSnapshot.user_id == user.id, ReadinessSnapshot.date == today()))
    if row is None:
        row = ReadinessSnapshot(user_id=user.id, date=today(), overall=overall, components=components)
        db.add(row)
    else:
        row.overall, row.components = overall, components
    db.flush()
    history = list(db.scalars(select(ReadinessSnapshot).where(
        ReadinessSnapshot.user_id == user.id, ReadinessSnapshot.date >= today() - dt.timedelta(days=90),
    ).order_by(ReadinessSnapshot.date)))
    week_ago = [h for h in history if h.date <= today() - dt.timedelta(days=7)]
    baseline = week_ago[-1].overall if week_ago else (history[0].overall if history else overall)

    stats = snapshot.topic_stats()
    started = [s for s in stats if s["done"]]
    weights = user.team.weights
    total = sum(weights.values()) or 1
    gaps = sorted(({"key": k, "label": LABELS[k], "score": components[k], "weight": weights.get(k, 0),
                    "points_available": round((100 - components[k]) * weights.get(k, 0) / total, 1)}
                   for k in components), key=lambda g: -g["points_available"])
    return {
        "overall": overall, "components": components, "labels": LABELS, "weights": weights,
        "strongest": max(started, key=lambda s: s["mastery"])["topic"] if started else None,
        "weakest": min(started, key=lambda s: s["mastery"])["topic"] if started else None,
        "gaps": gaps, "weekly_improvement": round(overall - baseline, 1),
        "history": [{"date": h.date, "overall": h.overall} for h in history],
    }
