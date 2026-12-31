"""Dashboard and analytics numbers. Everything is computed from stored rows."""
import datetime as dt
from collections import Counter, defaultdict

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.config import today
from app.models import Question, RevisionAttempt, RevisionSchedule, StudySession, User
from app.services import scoring

CORE_TRACKS = {"dsa": "DSA", "core_cs": "Core CS", "sql_dbms": "SQL & DBMS", "system_design": "System Design",
               "ai_ml": "AI/ML"}


def questions_for(db: Session, user: User) -> list[Question]:
    return list(db.scalars(select(Question).where(
        or_(Question.team_id.is_(None), Question.team_id == user.team.id)).order_by(Question.position, Question.id)))


class Stats:
    def __init__(self, db: Session, user: User, questions: list[Question]):
        self.db, self.user, self.questions = db, user, questions
        self.snap = scoring.Snapshot(db, user, questions)
        self.by_id = {q.id: q for q in questions}
        self.sessions = list(db.scalars(select(StudySession).where(
            StudySession.user_id == user.id, StudySession.ended_at.is_not(None))))
        self.completed = [(p.completed_at, self.by_id[qid]) for qid, p in self.snap.progress.items()
                          if p.completed_at and qid in self.by_id]
        self.attempts = list(db.scalars(select(RevisionAttempt).where(RevisionAttempt.user_id == user.id)))

    def activity(self) -> Counter:
        """date -> number of meaningful study actions."""
        counts: Counter = Counter()
        for when, _ in self.completed:
            counts[when.date()] += 1
        for a in self.attempts:
            counts[a.created_at.date()] += 1
        for s in self.sessions:
            if s.minutes >= 10:
                counts[s.started_at.date()] += 1
        for r in self.snap.assessments:
            counts[r.date] += 1
        for m in self.snap.mocks:
            counts[m.date] += 1
        return counts

    def streak(self, activity: Counter) -> int:
        day = today() if activity[today()] else today() - dt.timedelta(days=1)
        count = 0
        while activity[day]:
            count, day = count + 1, day - dt.timedelta(days=1)
        return count

    def series(self, days: int) -> list[dict]:
        minutes, solved, revised = Counter(), Counter(), Counter()
        for s in self.sessions:
            minutes[s.started_at.date()] += s.minutes
        for when, q in self.completed:
            if q.kind in ("coding", "sql"):
                solved[when.date()] += 1
        for a in self.attempts:
            revised[a.created_at.date()] += 1
        dates = [today() - dt.timedelta(days=i) for i in range(days - 1, -1, -1)]
        return [{"date": d, "minutes": minutes[d], "solved": solved[d], "revised": revised[d]} for d in dates]

    def completion(self) -> dict[str, float]:
        """Share of Must Do and Important items completed, per area."""
        totals: dict[str, list[int]] = defaultdict(lambda: [0, 0])
        for q in self.questions:
            area = scoring.component_of(q)
            if area and q.priority != "Optional":
                totals[area][0] += self.snap.done(q)
                totals[area][1] += 1
                totals["overall"][0] += self.snap.done(q)
                totals["overall"][1] += 1
        return {k: round(100 * totals[k][0] / totals[k][1], 1) if totals[k][1] else 0.0
                for k in (*CORE_TRACKS, "overall")}

    def solved(self) -> dict:
        dsa = [(w, q) for w, q in self.completed if q.track == "dsa"]
        difficulty = Counter(q.difficulty for _, q in dsa)
        return {"total": len(dsa), "today": sum(1 for w, q in self.completed
                                                 if w.date() == today() and q.kind in ("coding", "sql")),
                "easy": difficulty["Easy"], "medium": difficulty["Medium"], "hard": difficulty["Hard"],
                "sql": sum(1 for _, q in self.completed if q.track == "sql"),
                "available": sum(1 for q in self.questions if q.track == "dsa")}

    def week(self) -> dict:
        series = self.series(7)
        activity = self.activity()
        return {"minutes": sum(d["minutes"] for d in series), "solved": sum(d["solved"] for d in series),
                "revised": sum(d["revised"] for d in series),
                "active_days": sum(1 for d in series if activity[d["date"]])}

    def points(self, since: dt.date | None = None) -> float:
        """Leaderboard points. Only activity the app records itself counts, and repeating it does not add up.

        Self-reported scores (outside assessments, mock interviews) are left out.
        """
        weight = {"Easy": 1.0, "Medium": 1.5, "Hard": 2.0}
        total = sum(10 * weight[q.difficulty] * self.snap.mastery_of(q)
                    for when, q in self.completed if since is None or when.date() >= since)
        # One successful revision per question per day.
        total += 3 * len({(a.question_id, a.created_at.date()) for a in self.attempts
                          if a.outcome in scoring.SUCCESS and (since is None or a.created_at.date() >= since)})
        # Best practice test per category per day: one point per correct answer, at most 10.
        best: dict[tuple, float] = {}
        for r in self.snap.assessments:
            if r.source == "practice" and not r.title.endswith("(over time)") and (since is None or r.date >= since):
                key = (r.date, r.category)
                best[key] = max(best.get(key, 0), min(r.score, 10))
        return round(total + sum(best.values()), 1)

    def summary(self) -> dict:
        activity = self.activity()
        readiness = scoring.readiness(self.snap)
        week = self.week()
        return {
            "id": self.user.id, "name": self.user.name, "completion": self.completion(), "solved": self.solved(),
            "readiness": readiness["overall"], "streak": self.streak(activity),
            "total_minutes": sum(s.minutes for s in self.sessions), "week": week,
            "consistency": round(100 * week["active_days"] / 7),
        }

    def due_count(self) -> int:
        return len(set(self.db.scalars(select(RevisionSchedule.question_id).where(
            RevisionSchedule.user_id == self.user.id, RevisionSchedule.status == "pending",
            RevisionSchedule.due_date <= today()))))
