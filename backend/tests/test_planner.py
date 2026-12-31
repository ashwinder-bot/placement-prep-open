import datetime as dt

from sqlalchemy import select

from app.core.config import today
from app.database.session import SessionLocal
from app.models import Question
from app.services.planner import build, is_review_day

PHASES = ["Trees", "Dynamic Programming", "Graphs", "Arrays and Hashing", "Strings", "Binary Search",
          "Two Pointers and Sliding Window", "Linked Lists", "Stack and Queue", "Heap and Priority Queue",
          "Recursion and Backtracking", "Greedy Algorithms", "Sorting, Bit Manipulation and Mathematics"]


def questions():
    with SessionLocal() as db:
        return list(db.scalars(select(Question).where(Question.team_id.is_(None)).order_by(Question.position)))


def test_seed_is_complete_and_unique():
    qs = questions()
    dsa = [q for q in qs if q.track == "dsa"]
    assert 300 <= len(dsa) <= 400
    assert sum(q.track == "sql" for q in qs) >= 40
    assert len({q.url for q in dsa}) == len(dsa)
    for q in dsa:
        assert q.title and q.url.startswith("https://") and q.difficulty in ("Easy", "Medium", "Hard")
        assert q.pattern and q.hint and q.time_complexity and q.space_complexity


def test_plan_follows_roadmap_order():
    qs = questions()
    by_id = {q.id: q for q in qs}
    for duration in (60, 75, 90):
        plan = build(qs, list(range(1, duration + 1)), duration)
        dsa = [by_id[p.question_id] for p in plan if p.category == "dsa"]
        order = list(dict.fromkeys(q.topic.name for q in dsa))
        assert order == PHASES, (duration, order)
        assert [q.position for q in dsa] == sorted(q.position for q in dsa)
        assert {q.id for q in qs if q.track == "dsa" and q.priority == "Must Do"} <= {q.id for q in dsa}
        per_day = {}
        for p in plan:
            if p.category == "dsa":
                per_day[p.day] = per_day.get(p.day, 0) + 1
                assert not is_review_day(p.day)
        assert all(3 <= n <= 5 for n in per_day.values()), per_day
        linked = [p.question_id for p in plan if p.question_id]
        assert len(linked) == len(set(linked)), "a question was scheduled twice"
        assert any(p.category == "assessment" and p.day == 7 for p in plan)


def test_day_one(alice):
    plan = alice.get("/api/plan").json()
    assert plan["start_date"] == "2027-01-06" and plan["duration_days"] == 90
    tasks = alice.get("/api/plan/day?date=2027-01-06").json()["tasks"]
    assert [t["title"] for t in tasks if t["category"] == "dsa"] == [
        "Binary Tree Inorder Traversal", "Binary Tree Preorder Traversal",
        "Binary Tree Postorder Traversal", "Maximum Depth of Binary Tree"]
    assert [t["title"] for t in tasks if t["category"] == "core"] == [
        "Object-Oriented Programming: Classes and Objects", "Object-Oriented Programming: Encapsulation"]


def test_replanning_keeps_completed_work(alice):
    tasks = alice.get("/api/plan/day?date=2027-01-06").json()["tasks"]
    done = tasks[0]
    alice.patch(f"/api/tasks/{done['id']}", json={"completed": True})
    noted = tasks[1]
    alice.patch(f"/api/tasks/{noted['id']}", json={"notes": "keep me"})
    custom = alice.post("/api/tasks", json={"date": str(today()), "title": "Custom thing"}).json()

    r = alice.put("/api/plan", json={"start_date": str(today()), "duration_days": 60})
    assert r.status_code == 200
    assert r.json()["target_date"] == str(today() + dt.timedelta(days=59))
    all_rows = alice.get("/api/export/roadmap.csv").text.splitlines()[1:]
    assert sum("Binary Tree Inorder Traversal" in line for line in all_rows) == 1
    day = alice.get(f"/api/plan/day?date={today()}").json()["tasks"]
    by_id = {t["id"]: t for t in day}
    assert by_id[noted["id"]]["notes"] == "keep me"
    assert custom["id"] in by_id
    assert any(line.endswith("yes") and "Inorder" in line for line in all_rows)


def test_reschedule_edit_delete_task(alice):
    task = alice.post("/api/tasks", json={"date": "2027-02-01", "title": "A"}).json()
    moved = alice.patch(f"/api/tasks/{task['id']}", json={"date": "2027-02-03", "title": "B"}).json()
    assert moved["date"] == "2027-02-03" and moved["title"] == "B"
    assert alice.delete(f"/api/tasks/{task['id']}").status_code == 204
