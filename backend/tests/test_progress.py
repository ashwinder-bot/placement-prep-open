"""Isolation between students, completion, progress and revision scheduling."""
import datetime as dt

from conftest import first_question, register

from app.core.config import today


def patch(client, qid, **body):
    r = client.patch(f"/api/questions/{qid}/progress", json=body)
    assert r.status_code == 200, r.text
    return r.json()


def test_completion_is_per_student(alice, bob):
    q = first_question(alice)
    patch(alice, q["id"], status="completed", notes="mine", confidence=4)
    theirs = bob.get(f"/api/questions/{q['id']}").json()
    assert theirs["progress"]["status"] == "not_started"
    assert theirs["progress"]["notes"] == ""
    assert theirs["schedule"] == []
    members = {m["name"]: m["status"] for m in theirs["members"]}
    assert members == {"Alice": "completed", "Bob": "not_started"}
    assert bob.get("/api/dashboard").json()["me"]["solved"]["total"] == 0


def test_private_records_are_isolated(alice, bob):
    mistake = alice.post("/api/mistakes", json={"mistake": "off by one"}).json()
    note = alice.post("/api/notes", json={"title": "private"}).json()
    shared = alice.post("/api/notes", json={"title": "shared", "shared": True}).json()
    task = alice.post("/api/tasks", json={"date": str(today()), "title": "mine"}).json()
    assert bob.get("/api/mistakes").json()["items"] == []
    assert [n["title"] for n in bob.get("/api/notes").json()] == ["shared"]
    assert bob.delete(f"/api/mistakes/{mistake['id']}").status_code == 404
    assert bob.delete(f"/api/notes/{note['id']}").status_code == 404
    assert bob.delete(f"/api/notes/{shared['id']}").status_code == 404
    assert bob.patch(f"/api/tasks/{task['id']}", json={"completed": True}).status_code == 404


def test_other_teams_see_nothing(alice):
    stranger = register("Stranger")
    topic = alice.get("/api/topics?track=dsa").json()[0]
    custom = alice.post("/api/questions", json={"title": "Ours", "topic_id": topic["id"]}).json()
    assert stranger.get(f"/api/questions/{custom['id']}").status_code == 404
    assert stranger.get(f"/api/dashboard").json()["members"][0]["name"] == "Stranger"
    assert stranger.get(f"/api/readiness?member_id={alice.user_id}").status_code == 404
    assert stranger.get(f"/api/questions?member_id={alice.user_id}").status_code == 404


def test_complete_schedules_revisions_and_undo_removes_them(alice):
    q = first_question(alice)
    data = patch(alice, q["id"], status="completed")
    assert [s["due_date"] for s in data["schedule"]] == [
        str(today() + dt.timedelta(days=n)) for n in (1, 3, 7, 14, 30)]
    data = patch(alice, q["id"], status="not_started")
    assert data["schedule"] == [] and data["progress"]["completed_at"] is None


def test_difficult_solutions_come_back_sooner(alice):
    q = first_question(alice)
    data = patch(alice, q["id"], outcome="solution")
    assert data["progress"]["status"] == "needs_practice"
    assert [s["interval_days"] for s in data["schedule"]] == [1, 2, 3, 5, 7, 14, 30]


def test_revision_attempts(alice):
    q = first_question(alice)
    patch(alice, q["id"], status="completed")
    attempt = lambda outcome: alice.post(f"/api/revisions/{q['id']}/attempt",
                                        json={"outcome": outcome, "confidence": 4}).json()
    data = attempt("independent")
    assert sum(s["status"] == "done" for s in data["schedule"]) == 1
    assert len(data["attempts"]) == 1
    data = attempt("mastered")
    assert data["revision_state"] == "mastered"
    assert all(s["status"] == "done" for s in data["schedule"])


def test_cannot_revise_unfinished_question(alice):
    q = first_question(alice)
    r = alice.post(f"/api/revisions/{q['id']}/attempt", json={"outcome": "independent", "confidence": 3})
    assert r.status_code == 409


def test_progress_calculation_and_task_sync(alice):
    before = alice.get("/api/dashboard").json()
    assert before["me"]["readiness"] == 0 and before["me"]["completion"]["overall"] == 0
    task = before["today_tasks"][0]
    assert task["title"] == "Binary Tree Inorder Traversal"
    alice.patch(f"/api/tasks/{task['id']}", json={"completed": True, "time_spent": 25, "confidence": 3})
    after = alice.get("/api/dashboard").json()
    assert after["me"]["solved"] == {**after["me"]["solved"], "total": 1, "easy": 1, "today": 1}
    assert after["me"]["total_minutes"] == 25
    assert after["me"]["completion"]["dsa"] > 0
    assert after["me"]["streak"] == 1
    assert after["today_tasks"][0]["completed"] is True
    question = alice.get(f"/api/questions/{task['question_id']}").json()
    assert question["progress"]["status"] == "completed" and question["time_spent"] == 25

    patch(alice, task["question_id"], status="not_started", time_spent=10)
    undone = alice.get("/api/dashboard").json()
    assert undone["today_tasks"][0]["completed"] is False
    assert undone["me"]["total_minutes"] == 10


def test_custom_topic_and_question_crud(alice):
    topic = alice.post("/api/topics", json={"name": "Our Topic", "track": "dsa"}).json()
    q = alice.post("/api/questions", json={"title": "Mine", "topic_id": topic["id"], "pattern": "DFS",
                                          "url": "https://example.com/p"}).json()
    assert q["code"].startswith("CUSTOM-") and q["custom"]
    edited = alice.put(f"/api/questions/{q['id']}", json={"title": "Renamed", "topic_id": topic["id"]}).json()
    assert edited["title"] == "Renamed"
    assert alice.delete(f"/api/questions/{q['id']}").status_code == 204
    built_in = first_question(alice)
    assert alice.delete(f"/api/questions/{built_in['id']}").status_code == 403
    bad = alice.post("/api/questions", json={"title": "x", "topic_id": topic["id"], "url": "javascript:alert(1)"})
    assert bad.status_code == 422
