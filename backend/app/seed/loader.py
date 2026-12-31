"""Idempotent seed pipeline. Safe to run on every start: existing rows are updated, never duplicated."""
import json
import re
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import SessionLocal
from app.models import Company, Question, QuestionPattern, QuizQuestion, Subtopic, Topic
from app.seed import companies as company_data
from app.seed import designs
from app.services.planner import template_days

DATA = Path(__file__).parent / "data"
CODE_PREFIX = {"dsa": "DSA", "sql": "SQL", "cs": "CS", "sysdesign": "SD", "aiml": "AI", "lang": "LANG"}


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower().replace("+", "p")).strip("-")


class Seeder:
    def __init__(self, db: Session):
        self.db = db
        self.topics = {t.key: t for t in db.scalars(select(Topic).where(Topic.team_id.is_(None)))}
        self.subtopics = {(s.topic_id, s.name): s for s in db.scalars(select(Subtopic))}
        self.patterns = {p.name: p for p in db.scalars(select(QuestionPattern))}
        self.questions = {q.seed_key: q for q in db.scalars(select(Question).where(Question.seed_key.is_not(None)))}
        self.counts: dict[str, int] = {}
        for q in self.questions.values():
            self.counts[q.track] = max(self.counts.get(q.track, 0), int(q.code.rsplit("-", 1)[1]))
        self.position = 0

    def topic(self, track: str, name: str, slug: str | None = None) -> Topic:
        slug = slug or slugify(name)
        key = f"{track}:{slug}"
        if key not in self.topics:
            position = sum(1 for t in self.topics.values() if t.track == track)
            topic = Topic(key=key, track=track, slug=slug, name=name, position=position)
            self.db.add(topic)
            self.db.flush()
            self.topics[key] = topic
        return self.topics[key]

    def subtopic(self, topic: Topic, name: str) -> Subtopic:
        if (topic.id, name) not in self.subtopics:
            position = sum(1 for k in self.subtopics if k[0] == topic.id)
            sub = Subtopic(topic_id=topic.id, name=name, position=position)
            self.db.add(sub)
            self.db.flush()
            self.subtopics[(topic.id, name)] = sub
        return self.subtopics[(topic.id, name)]

    def question(self, key: str, track: str, topic: Topic, sub: str, pattern: str = "", **fields) -> None:
        # Resolve related rows first: creating them flushes the session.
        subtopic_id = self.subtopic(topic, sub).id
        if pattern and pattern not in self.patterns:
            self.patterns[pattern] = QuestionPattern(name=pattern)
            self.db.add(self.patterns[pattern])
            self.db.flush()
        self.position += 1
        q = self.questions.get(key)
        if q is None:
            self.counts[track] = self.counts.get(track, 0) + 1
            q = Question(seed_key=key, code=f"{CODE_PREFIX[track]}-{self.counts[track]:04d}", track=track)
            self.db.add(q)
            self.questions[key] = q
        q.topic_id, q.subtopic_id = topic.id, subtopic_id
        q.pattern_id = self.patterns[pattern].id if pattern else None
        q.position = self.position
        for name, value in fields.items():
            setattr(q, name, value)

    def problems(self) -> None:
        for item in json.loads((DATA / "catalog.json").read_text()):
            topic = self.topic(item["track"], item["topic"])
            self.question(
                f"{item['track']}:{item['url']}", item["track"], topic, item["subtopic"], item["pattern"],
                kind="sql" if item["track"] == "sql" else "coding", title=item["title"],
                difficulty=item["difficulty"], priority=item["priority"], lc_number=item["number"],
                url=item["url"], source=item["source"], premium=item["premium"], est_minutes=item["minutes"],
                time_complexity=item["time_complexity"], space_complexity=item["space_complexity"],
                hint=item["hint"],
            )

    def concepts(self) -> None:
        """'# track|Topic|slug', '## Subtopic', then 'Title|Explanation|Question => Answer'."""
        for filename in ("cs.txt", "more.txt"):
            track = sub = ""
            topic = None
            for line in (DATA / filename).read_text().splitlines():
                if not line.strip():
                    continue
                if line.startswith("## "):
                    sub = line[3:]
                elif line.startswith("# "):
                    track, name, slug = line[2:].split("|")
                    topic = self.topic(track, name, slug)
                else:
                    # Explanations and code may contain '|', so split at the edges only.
                    title, rest = line.split("|", 1)
                    explanation, qa = rest.rsplit("|", 1)
                    question, _, answer = qa.partition(" => ")
                    self.question(
                        f"{track}:{topic.slug}:{title}", track, topic, sub, kind="concept", title=title,
                        difficulty="Medium", priority="Important", est_minutes=20, hint="",
                        details={"explanation": explanation, "interview": [{"q": question, "a": answer}]},
                    )

    def designs(self) -> None:
        for slug, sub, entries in (("lld", "LLD Practice Problems", designs.LLD),
                                   ("hld", "HLD Practice Problems", designs.HLD)):
            topic = self.topic("sysdesign", "Low-Level Design" if slug == "lld" else "High-Level Design", slug)
            for title, *values in entries:
                details = {field: [v.strip() for v in value.split("; ")] if field in (
                    "functional", "non_functional", "api", "followups") else value
                    for field, value in zip(designs.FIELDS, values, strict=True)}
                self.question(f"sysdesign:{slug}:design:{title}", "sysdesign", topic, sub, kind="design",
                              title=f"Design: {title}", difficulty="Hard" if slug == "hld" else "Medium",
                              priority="Must Do", est_minutes=60, details=details)

    def quizzes(self) -> None:
        existing = {(q.category, q.prompt): q for q in self.db.scalars(select(QuizQuestion))}
        category = ""
        for line in (DATA / "mcq.txt").read_text().splitlines():
            if not line.strip():
                continue
            if line.startswith("# "):
                category = line[2:]
                continue
            prompt, options, answer, explanation = line.rsplit("|", 3)
            row = existing.get((category, prompt))
            if row is None:
                row = QuizQuestion(category=category, prompt=prompt)
                self.db.add(row)
            row.options, row.answer, row.explanation = options.split(";"), int(answer), explanation

    def companies(self) -> None:
        existing = {c.name: c for c in self.db.scalars(select(Company).where(Company.team_id.is_(None)))}
        for name, category, url in company_data.COMPANIES:
            row = existing.get(name)
            if row is None:
                row = Company(name=name)
                self.db.add(row)
            row.category, row.careers_url, row.profile = category, url, company_data.PROFILES[category]


def seed(db: Session) -> None:
    seeder = Seeder(db)
    seeder.problems()
    seeder.concepts()
    seeder.designs()
    seeder.quizzes()
    seeder.companies()
    db.flush()
    seeded = list(db.scalars(select(Question).where(Question.team_id.is_(None)).order_by(Question.position)))
    days = template_days(seeded, duration=90)
    for q in seeded:
        q.recommended_day = days.get(q.id)
    db.commit()


if __name__ == "__main__":
    with SessionLocal() as session:
        seed(session)
    print("Seed complete")
