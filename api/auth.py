"""
JWT-based authentication and role-based access control.

Replaces Week 4's static X-API-Key middleware with real user accounts:

- Passwords are hashed with bcrypt (see api/services/auth_service.py) --
  the database never stores plaintext passwords.
- On successful login a signed JWT is issued, carrying the user's id,
  username, and role in its payload (see generate_token).
- @token_required validates the `Authorization: Bearer <token>` header
  on a route and attaches the decoded payload to flask.g.current_user.
- @roles_required(*roles) does the same token validation and further
  restricts the route to specific roles (e.g. "admin").

The signing secret (JWT_SECRET_KEY) is read from the environment, never
hard-coded, so the same code is safe to run across dev/test/prod with
different secrets per environment (see .env.example).
"""

import os
import logging
from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt
from flask import request, jsonify, g

logger = logging.getLogger("library.api.auth")

JWT_SECRET_KEY = os.environ.get(
    "JWT_SECRET_KEY", "dev-secret-change-me-to-a-random-32-byte-value"
)
JWT_ALGORITHM = "HS256"
JWT_EXP_MINUTES = int(os.environ.get("JWT_EXP_MINUTES", "60"))


def generate_token(user: dict) -> str:
    """Issue a signed JWT for a user row/dict with id, username, role."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user["id"]),
        "username": user["username"],
        "role": user["role"],
        "iat": now,
        "exp": now + timedelta(minutes=JWT_EXP_MINUTES),
    }
    return jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)


def decode_token(token: str) -> dict:
    """Decode and verify a JWT. Raises jwt.PyJWTError subclasses on failure."""
    return jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])


def _extract_bearer_token():
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    return header.split(" ", 1)[1].strip()


def _authenticate():
    """
    Validate the request's bearer token.

    Returns (payload, None) on success, or (None, (response, status))
    on failure, so callers can `return error` directly from a route.
    """
    token = _extract_bearer_token()
    if not token:
        return None, (jsonify({
            "error": "Unauthorized",
            "message": "Missing Authorization: Bearer <token> header.",
        }), 401)
    try:
        payload = decode_token(token)
    except jwt.ExpiredSignatureError:
        return None, (jsonify({"error": "Unauthorized", "message": "Token has expired."}), 401)
    except jwt.InvalidTokenError:
        return None, (jsonify({"error": "Unauthorized", "message": "Invalid token."}), 401)
    return payload, None


def token_required(f):
    """Require any valid, non-expired JWT. Any authenticated role passes."""
    @wraps(f)
    def wrapper(*args, **kwargs):
        payload, error = _authenticate()
        if error:
            return error
        g.current_user = payload
        return f(*args, **kwargs)
    return wrapper


def roles_required(*roles):
    """Require a valid JWT AND that its role is one of `roles`."""
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            payload, error = _authenticate()
            if error:
                return error
            if payload.get("role") not in roles:
                logger.warning(
                    "Forbidden: user=%s role=%s attempted an action requiring %s",
                    payload.get("username"), payload.get("role"), roles,
                )
                return jsonify({
                    "error": "Forbidden",
                    "message": f"This action requires one of these roles: {', '.join(roles)}.",
                }), 403
            g.current_user = payload
            return f(*args, **kwargs)
        return wrapper
    return decorator
