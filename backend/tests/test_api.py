"""End-to-end passes over the remaining endpoints."""
from conftest import first_question

from app.core.config import today


def test_every_read_endpoint(alice, bob):
    for path in ("/api/health", "/api/config", "/api/dashboard", "/api/readiness", "/api/analytics",
                 "/api/team", "/api/team/compare", "/api/notifications", "/api/revisions", "/api/sessions",
                 "/api/mistakes", "/api/notes", "/api/mocks", "/api/assessments", "/api/quizzes", "/api/companies",
                 "/api/topics", "/api/plan", "/api/plan/days", "/api/plan/day",
                 "/api/calendar?start=2027-01-01&end=2027-01-31", "/api/export/progress.csv",
                 "/api/export/roadmap.csv", "/api/questions?sort=day&search=tree",
                 "/api/questions?sort=difficulty&status=not_started&day=1&revision_state=none"):
        r = alice.get(path)
        assert r.status_code == 200, f"{path}: {r.text}"


def test_filters_and_pagination(alice):
    page = alice.get("/api/questions?track=dsa&page_size=5&page=2").json()
    assert page["total"] >= 300 and len(page["items"]) == 5
    hard = alice.get("/api/questions?track=dsa&difficulty=Hard&priority=Must Do").json()
    assert all(i["difficulty"] == "Hard" and i["priority"] == "Must Do" for i in hard["items"])
    assert alice.get("/api/questions?search=94").json()["items"][0]["lc_number"] == 94
    day1 = alice.get("/api/questions?track=dsa&day=1").json()
    assert day1["total"] == 4


def test_timer_and_shared_sessions(alice, bob):
    q = first_question(alice)
    assert alice.post("/api/sessions/start", json={"question_id": q["id"], "shared": True}).status_code == 201
    assert alice.post("/api/sessions/start", json={}).status_code == 409
    stopped = alice.post("/api/sessions/stop").json()
    assert stopped["minutes"] == 1
    assert alice.post("/api/sessions/stop").status_code == 409
    assert bob.post(f"/api/sessions/{stopped['id']}/join").status_code == 201
    assert bob.post(f"/api/sessions/{stopped['id']}/join").status_code == 409
    assert bob.delete(f"/api/sessions/{stopped['id']}").status_code == 404
    assert alice.post("/api/sessions", json={"minutes": 30}).status_code == 201


def test_quiz_is_scored_on_the_server(alice):
    started = alice.post("/api/quizzes/start", json={"category": "SQL Assessment", "count": 5}).json()
    assert len(started["questions"]) == 5 and "answer" not in started["questions"][0]
    result = alice.post(f"/api/quizzes/{started['attempt_id']}/submit", json={"answers": {}}).json()
    assert result["score"] == 0 and len(result["review"]) == 5
    again = alice.post(f"/api/quizzes/{started['attempt_id']}/submit", json={"answers": {}})
    assert again.status_code == 409
    row = alice.get("/api/assessments").json()[0]
    assert row["source"] == "practice"
    assert alice.put(f"/api/assessments/{row['id']}", json={
        "date": str(today()), "title": "x", "category": "y", "score": 5, "max_score": 5,
        "accuracy": 100}).status_code == 403


def test_companies_events_and_csv_safety(alice, bob):
    companies = alice.get("/api/companies").json()
    assert len(companies) == 26
    google = next(c for c in companies if c["name"] == "Google")
    app = {"status": "applied", "assessment_date": str(today()), "notes": "n"}
    assert alice.put(f"/api/companies/{google['id']}/application", json=app).status_code == 200
    assert next(c for c in bob.get("/api/companies").json() if c["id"] == google["id"])["application"] is None
    assert alice.get(f"/api/questions?company_id={google['id']}").json()["total"] > 0
    mine = alice.post("/api/companies", json={"name": "Startup"}).json()
    q = first_question(alice)
    assert alice.put(f"/api/questions/{q['id']}/companies/{mine['id']}").json()["tagged"] is True
    assert alice.get(f"/api/questions?company_id={mine['id']}").json()["total"] == 1
    assert alice.delete(f"/api/companies/{mine['id']}").status_code == 204

    event = alice.post("/api/events", json={"kind": "interview", "title": "R1", "date": str(today())}).json()
    assert bob.delete(f"/api/events/{event['id']}").status_code == 404
    assert alice.put(f"/api/events/{event['id']}", json={
        "kind": "interview", "title": "R2", "date": str(today()), "time": "10:30", "shared": True}).status_code == 200
    cal = bob.get(f"/api/calendar?start={today()}&end={today()}").json()
    assert cal["events"][0]["title"] == "R2"
    assert alice.delete(f"/api/events/{event['id']}").status_code == 204

    alice.patch(f"/api/questions/{q['id']}/progress", json={"notes": "=HYPERLINK(1)"})
    assert "'=HYPERLINK(1)" in alice.get("/api/export/progress.csv").text


def test_compare(alice, bob):
    items = alice.get("/api/questions?track=dsa&page_size=2").json()["items"]
    for client in (alice, bob):
        client.patch(f"/api/questions/{items[0]['id']}/progress", json={"status": "completed"})
    alice.patch(f"/api/questions/{items[1]['id']}/progress", json={"status": "completed"})
    data = alice.get("/api/team/compare").json()
    assert data["combined"]["solved_by_all"] == 1 and data["combined"]["solved_by_any"] == 2
    assert {m["name"]: m["solved_only"] for m in data["members"]} == {"Alice": 1, "Bob": 0}
    assert data["leaderboard"][0]["name"] == "Alice"


def test_leaderboard_points_cannot_be_farmed(alice):
    def points():
        return alice.get("/api/team/compare").json()["leaderboard"][0]["points"]

    question = first_question(alice)
    alice.patch(f"/api/questions/{question['id']}/progress", json={"status": "completed"})

    def revise():
        r = alice.post(f"/api/revisions/{question['id']}/attempt", json={"outcome": "independent", "confidence": 3})
        assert r.status_code == 200, r.text

    for _ in range(3):
        revise()
    after_three = points()
    revise()
    assert points() == after_three

    r = alice.post("/api/assessments", json={
        "date": "2027-01-06", "title": "Outside test", "category": "Mixed", "score": 100, "max_score": 100,
        "accuracy": 100})
    assert r.status_code == 201, r.text
    assert points() == after_three
