"""
Tests for authentication, JWTs, and role-based access control.

Split into two groups, per the Week 5 learning outcomes:
- Unit tests that call api.services.auth_service directly (arrange-act-
  assert on the service layer, no Flask/HTTP involved).
- Integration tests that go through the Flask test client and real
  HTTP-shaped requests/responses.
"""

import pytest

from api.services import auth_service
from utils.exceptions import AuthenticationError, ValidationError

# ---------------------------------------------------------------------
# Unit tests: service-layer logic in isolation
# ---------------------------------------------------------------------


def test_password_hash_and_verify_roundtrip():
    # Arrange
    password = "correct-horse-battery-staple"
    # Act
    hashed = auth_service._hash_password(password)
    # Assert
    assert hashed != password
    assert auth_service._verify_password(password, hashed) is True
    assert auth_service._verify_password("wrong-password", hashed) is False


def test_register_user_service_rejects_short_password():
    with pytest.raises(ValidationError):
        auth_service.register_user({
            "username": "shortpw",
            "email": "shortpw@example.com",
            "password": "short",
        })


def test_register_user_service_rejects_invalid_role():
    with pytest.raises(ValidationError):
        auth_service.register_user({
            "username": "badrole",
            "email": "badrole@example.com",
            "password": "long-enough-password",
            "role": "superadmin",
        })


def test_login_user_service_rejects_unknown_username(temp_db):
    # Pure service-layer test, but still needs the users table to exist
    # in the temp DB -- init_db() is normally called by create_app().
    from database.connection import init_db
    init_db()
    with pytest.raises(AuthenticationError):
        auth_service.login_user({"username": "nobody", "password": "whatever123"})


# ---------------------------------------------------------------------
# Integration tests: real HTTP requests via the Flask test client
# ---------------------------------------------------------------------


def test_register_returns_user_without_password_hash(client):
    resp = client.post("/api/auth/register", json={
        "username": "alice",
        "email": "alice@example.com",
        "password": "correct-horse-battery-staple",
        "role": "member",
    })
    assert resp.status_code == 201
    body = resp.get_json()
    assert body["username"] == "alice"
    assert "password_hash" not in body
    assert "password" not in body


def test_register_duplicate_username_returns_409(client):
    payload = {
        "username": "bob",
        "email": "bob@example.com",
        "password": "correct-horse-battery-staple",
    }
    client.post("/api/auth/register", json=payload)
    resp = client.post("/api/auth/register", json={**payload, "email": "other@example.com"})
    assert resp.status_code == 409


def test_login_returns_bearer_token_and_role(client):
    client.post("/api/auth/register", json={
        "username": "carol",
        "email": "carol@example.com",
        "password": "correct-horse-battery-staple",
        "role": "admin",
    })
    resp = client.post("/api/auth/login", json={
        "username": "carol", "password": "correct-horse-battery-staple",
    })
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["token_type"] == "bearer"
    assert body["user"]["role"] == "admin"
    assert isinstance(body["access_token"], str) and len(body["access_token"]) > 10


def test_login_wrong_password_returns_401(client):
    client.post("/api/auth/register", json={
        "username": "dave",
        "email": "dave@example.com",
        "password": "correct-horse-battery-staple",
    })
    resp = client.post("/api/auth/login", json={
        "username": "dave", "password": "wrong-password",
    })
    assert resp.status_code == 401


def test_protected_route_without_token_returns_401(client):
    resp = client.get("/api/books")
    assert resp.status_code == 401


def test_protected_route_with_garbage_token_returns_401(client):
    resp = client.get("/api/books", headers={"Authorization": "Bearer not-a-real-token"})
    assert resp.status_code == 401


def test_me_endpoint_reflects_token_claims(client, member_headers):
    resp = client.get("/api/auth/me", headers=member_headers)
    assert resp.status_code == 200
    assert resp.get_json()["role"] == "member"
