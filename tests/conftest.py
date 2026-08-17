"""
Shared fixtures for the API test suite.

Follows the same temp-DB pattern as Week 4: redirect
database.connection.DB_PATH to a throwaway file per test so the real
data/library.db is never touched and no state leaks between tests.

New in v5: fixtures that register + log in real admin/member accounts
and return ready-to-use `Authorization: Bearer <token>` header dicts,
since every protected route now needs a JWT instead of a static API key.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import database.connection as connection  # noqa: E402

TEST_PASSWORD = "correct-horse-battery-staple"


@pytest.fixture(autouse=True)
def temp_db(monkeypatch, tmp_path):
    db_file = tmp_path / "test_library.db"
    monkeypatch.setattr(connection, "DB_PATH", db_file)
    monkeypatch.setattr(connection, "DATA_DIR", tmp_path)
    yield db_file


@pytest.fixture
def client():
    from api.app import create_app
    app = create_app()
    app.testing = True
    with app.test_client() as c:
        yield c


def _register_and_login(client, username: str, role: str) -> dict:
    """Register a user with the given role, log in, and return an
    Authorization header dict carrying their access token."""
    client.post("/api/auth/register", json={
        "username": username,
        "email": f"{username}@example.com",
        "password": TEST_PASSWORD,
        "role": role,
    })
    resp = client.post("/api/auth/login", json={
        "username": username,
        "password": TEST_PASSWORD,
    })
    token = resp.get_json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_headers(client):
    return _register_and_login(client, "admin_user", "admin")


@pytest.fixture
def member_headers(client):
    return _register_and_login(client, "member_user", "member")


@pytest.fixture
def auth_headers(admin_headers):
    """Alias for tests that just need *some* authenticated user and
    don't care about role (kept for readability/backwards-compatibility
    with the Week 4 test style)."""
    return admin_headers
