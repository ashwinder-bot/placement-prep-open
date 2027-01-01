import time

from conftest import make_client, register

from app.core import totp
from app.core.config import get_settings


def login(email="alice@example.com", password="password123", **extra):
    return make_client().post("/api/auth/login", json={"email": email, "password": password, **extra})


def test_totp_matches_the_rfc_vector():
    assert totp.code_at("GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ", 59 // 30) == "287082"


def test_recovery_code_resets_the_password_once():
    client = make_client()
    code = client.post("/api/auth/register", json={
        "name": "Alice", "email": "alice@example.com", "password": "password123"}).json()["recovery_code"]
    body = {"email": "alice@example.com", "recovery_code": code.lower().replace("-", ""), "new_password": "fresh-pass-1"}
    assert make_client().post("/api/auth/reset", json=body).status_code == 200
    assert client.get("/api/auth/me").status_code == 401  # old sessions end
    assert login().status_code == 401
    assert login(password="fresh-pass-1").status_code == 200
    assert make_client().post("/api/auth/reset", json=body).status_code == 401


def test_two_step_sign_in(alice):
    assert alice.post("/api/auth/2fa/setup", json={"password": "wrong-one"}).status_code == 400
    secret = alice.post("/api/auth/2fa/setup", json={"password": "password123"}).json()["secret"]
    step = int(time.time()) // 30
    assert alice.post("/api/auth/2fa/enable", json={"code": totp.code_at(secret, step - 1)}).status_code == 200
    assert login().status_code == 401
    code = totp.code_at(secret, step)
    assert login(otp=code).status_code == 200
    assert login(otp=code).status_code == 401  # a code cannot be replayed
    assert alice.post("/api/auth/2fa/disable", json={"password": "password123"}).status_code == 200
    assert login().status_code == 200


def test_deleting_an_account_removes_only_that_student(alice, bob):
    assert bob.post("/api/auth/delete-account", json={"password": "wrong-one"}).status_code == 400
    assert bob.post("/api/auth/delete-account", json={"password": "password123"}).status_code == 204
    assert login("bob@example.com").status_code == 401
    assert [m["name"] for m in alice.get("/api/team").json()["members"]] == ["Alice"]
    assert alice.post("/api/auth/delete-account", json={"password": "password123"}).status_code == 204
    again = register("Alice")
    assert again.get("/api/dashboard").status_code == 200


def test_signup_refuses_a_domain_that_cannot_receive_mail(monkeypatch):
    monkeypatch.setattr(get_settings(), "check_email_domain", True)
    body = {"name": "Eve", "email": "eve@example.com", "password": "password123"}  # example.com publishes a null MX
    assert make_client().post("/api/auth/register", json=body).status_code == 422
