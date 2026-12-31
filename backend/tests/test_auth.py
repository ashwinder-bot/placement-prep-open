from conftest import HEADERS, make_client, register
from fastapi.testclient import TestClient

from app.core.config import get_settings, today
from app.main import app


def test_protected_routes_need_login():
    client = make_client()
    for path in ("/api/dashboard", "/api/questions", "/api/plan", "/api/export/progress.csv", "/api/team"):
        assert client.get(path).status_code == 401, path


def test_register_login_logout(alice):
    assert alice.get("/api/auth/me").json()["name"] == "Alice"
    cookie = alice.cookies.get("pp_session")
    assert cookie
    alice.post("/api/auth/logout")
    assert alice.get("/api/auth/me").status_code == 401
    bad = alice.post("/api/auth/login", json={"email": "alice@example.com", "password": "nope-nope"})
    assert bad.status_code == 401
    assert alice.post("/api/auth/login", json={"email": "ALICE@example.com", "password": "password123"}).status_code == 200


def test_password_is_hashed(alice):
    from app.database.session import SessionLocal
    from app.models import User
    with SessionLocal() as db:
        assert db.get(User, alice.user_id).password_hash.startswith("$argon2")


def test_duplicate_email_rejected(alice):
    r = make_client().post("/api/auth/register", json={
        "name": "X", "email": "alice@example.com", "password": "password123"})
    assert r.status_code == 409


def test_missing_csrf_header_rejected(alice):
    raw = TestClient(app, cookies=alice.cookies)
    assert raw.post("/api/plan/redistribute").status_code == 403
    assert raw.post("/api/plan/redistribute", headers=HEADERS).status_code == 200


def test_password_change_revokes_other_sessions(alice):
    other = make_client()
    other.post("/api/auth/login", json={"email": "alice@example.com", "password": "password123"})
    r = alice.patch("/api/auth/me", json={"current_password": "password123", "new_password": "newpassword1"})
    assert r.status_code == 200
    assert other.get("/api/auth/me").status_code == 401
    assert alice.get("/api/auth/me").status_code == 200


def test_login_throttled():
    register("Alice")
    client = make_client()
    codes = [client.post("/api/auth/login", json={"email": "alice@example.com", "password": "wrong-pass"}).status_code
             for _ in range(10)]
    assert codes[-1] == 429


def test_signup_code(monkeypatch):
    from app.core.config import get_settings
    monkeypatch.setattr(get_settings(), "signup_code", "letmein")
    body = {"name": "A", "email": "a@example.com", "password": "password123"}
    assert make_client().post("/api/auth/register", json=body).status_code == 403
    assert make_client().post("/api/auth/register", json={**body, "signup_code": "letmein"}).status_code == 201


def test_plan_starts_today_without_a_configured_date(monkeypatch):
    monkeypatch.setattr(get_settings(), "default_start_date", None)
    client = register("Carol")
    assert client.get("/api/plan").json()["start_date"] == today().isoformat()


def test_group_size_is_limited(alice, monkeypatch):
    monkeypatch.setattr(get_settings(), "group_size", 1)
    invite = alice.get("/api/team").json()["invite_code"]
    r = make_client().post("/api/auth/register", json={
        "name": "Dan", "email": "dan@example.com", "password": "password123", "invite_code": invite})
    assert r.status_code == 409
