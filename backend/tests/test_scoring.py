import datetime as dt

from conftest import first_question

from app.core.config import today
from app.models import UserQuestionProgress
from app.services.scoring import mastery


def progress(**kw):
    base = dict(completed_at=dt.datetime.now(), confidence=0, outcome=None, mastered=False)
    return UserQuestionProgress(**{**base, **kw})


def test_mastery_needs_more_than_a_tick():
    assert mastery(None, 0) == 0
    ticked = mastery(progress(), 0)
    assert ticked < 0.35
    assert mastery(progress(confidence=5, outcome="independent"), 3) == 1.0
    assert mastery(progress(confidence=3, outcome="solution"), 0) < mastery(progress(confidence=3, outcome="independent"), 0)
    assert mastery(progress(mastered=True, outcome="mastered"), 0) >= 0.95


def test_oa_and_mock_components(alice, bob):
    result = {"date": str(today()), "title": "OA", "category": "Mixed", "score": 8, "max_score": 10, "accuracy": 80}
    alice.post("/api/assessments", json=result)
    data = alice.get("/api/readiness").json()
    assert data["components"]["oa"] == round(80 / 3, 1)
    for _ in range(2):
        alice.post("/api/assessments", json=result)
    mock = {"interviewer_id": bob.user_id, "candidate_id": alice.user_id, "date": str(today()), "area": "DSA",
            "questions_asked": "LCA", **{k: 7 for k in (
                "correctness", "communication", "problem_solving", "time_complexity", "code_quality", "confidence")}}
    for _ in range(3):
        assert bob.post("/api/mocks", json=mock).status_code == 201
    data = alice.get("/api/readiness").json()
    assert data["components"]["oa"] == 80 and data["components"]["mock"] == 70
    assert data["overall"] == round(80 * 0.10 + 70 * 0.05, 1)


def test_weights_are_configurable(alice):
    alice.post("/api/assessments", json={"date": str(today()), "title": "OA", "category": "Mixed",
                                        "score": 10, "max_score": 10, "accuracy": 100})
    weights = {k: 0 for k in ("dsa", "core_cs", "sql_dbms", "system_design", "ai_ml", "mock")} | {"oa": 100}
    assert alice.patch("/api/team", json={"weights": weights}).status_code == 200
    assert alice.get("/api/readiness").json()["overall"] == round(100 / 3, 1)
    assert alice.patch("/api/team", json={"weights": {"dsa": 1}}).status_code == 422
