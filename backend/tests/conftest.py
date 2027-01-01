"""Tests run against a throwaway database. Set TEST_DATABASE_URL to use PostgreSQL instead of SQLite."""
import os
import tempfile

_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL") or f"sqlite:///{_tmp}/test.db"
os.environ["ENVIRONMENT"] = "development"
os.environ["SIGNUP_CODE"] = ""
os.environ["CHECK_EMAIL_DOMAIN"] = "false"  # no DNS lookups in tests
os.environ["DEFAULT_START_DATE"] = "2027-01-06"
os.environ["STATIC_DIR"] = f"{_tmp}/none"

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings

Settings.model_config["env_file"] = None  # a developer's .env must not affect tests

from app.core import security
from app.database.session import Base, SessionLocal, engine
from app.main import app
from app.seed.loader import seed

HEADERS = {"X-Requested-With": "placement-prep"}
USER_TABLES_KEEP = {"topics", "subtopics", "question_patterns", "quiz_questions"}


@pytest.fixture(scope="session", autouse=True)
def database():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed(db)
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture(autouse=True)
def clean(database):
    security._failures.clear()
    yield
    with engine.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            if table.name in USER_TABLES_KEEP:
                continue
            if table.name in ("questions", "companies"):
                conn.execute(table.delete().where(table.c.team_id.is_not(None)))
            else:
                conn.execute(table.delete())


def make_client() -> TestClient:
    return TestClient(app, headers=HEADERS)


def register(name: str, invite: str = "") -> TestClient:
    client = make_client()
    r = client.post("/api/auth/register", json={
        "name": name, "email": f"{name.lower()}@example.com", "password": "password123", "invite_code": invite})
    assert r.status_code == 201, r.text
    client.user_id = r.json()["id"]
    return client


@pytest.fixture
def alice():
    return register("Alice")


@pytest.fixture
def bob(alice):
    return register("Bob", alice.get("/api/team").json()["invite_code"])


def first_question(client, **params) -> dict:
    return client.get("/api/questions", params={"track": "dsa", **params}).json()["items"][0]
