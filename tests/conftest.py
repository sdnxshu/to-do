"""
Pytest fixtures shared across all test files.

We spin up a fresh in-memory SQLite DB for every test function so tests
are fully isolated — no leftover data between runs.
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from main import app

# ── In-memory SQLite (never touches the real todos.db) ───────────────────────
TEST_DATABASE_URL = "sqlite:///:memory:"


@pytest.fixture(scope="function")
def db_engine():
    engine = create_engine(
        TEST_DATABASE_URL, connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture(scope="function")
def client(db_engine):
    """TestClient wired to a fresh in-memory DB."""
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=db_engine)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


# ── Convenience helpers ───────────────────────────────────────────────────────

def register_and_login(client: TestClient, username="testuser", password="secret123"):
    """Register a user and return their auth headers."""
    client.post("/auth/register", json={
        "email": f"{username}@example.com",
        "username": username,
        "password": password,
    })
    res = client.post("/auth/login", data={"username": username, "password": password})
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}