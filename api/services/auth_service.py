"""
Auth service: user registration and login.

Registration hashes the password with bcrypt before it ever reaches the
database -- the `users` table stores password_hash only, never
plaintext. Login re-checks the supplied password against the stored
hash with bcrypt.checkpw and, on success, issues a signed JWT via
api.auth.generate_token.
"""

import bcrypt

from repositories.user_repository import UserRepository
from utils.exceptions import ValidationError, AuthenticationError
from utils.validators import require_non_empty, validate_email
from api.auth import generate_token
from api.serializers import row_to_dict

users = UserRepository()

VALID_ROLES = ("admin", "member")
MIN_PASSWORD_LENGTH = 8


def _hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def _verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def _strip_password_hash(user: dict) -> dict:
    user.pop("password_hash", None)
    return user


def register_user(data: dict) -> dict:
    username = require_non_empty(data.get("username"), "username")
    email = validate_email(data.get("email"))

    password = data.get("password")
    if not password or len(password) < MIN_PASSWORD_LENGTH:
        raise ValidationError(
            f"password must be at least {MIN_PASSWORD_LENGTH} characters long."
        )

    role = data.get("role", "member")
    if role not in VALID_ROLES:
        raise ValidationError(f"role must be one of {list(VALID_ROLES)}.")

    password_hash = _hash_password(password)
    user_id = users.add_user(username, email, password_hash, role)
    return _strip_password_hash(row_to_dict(users.get_by_id(user_id)))


def login_user(data: dict) -> dict:
    username = require_non_empty(data.get("username"), "username")
    password = data.get("password")
    if not password:
        raise ValidationError("password is required.")

    row = users.get_by_username(username)
    if row is None or not _verify_password(password, row["password_hash"]):
        # Deliberately generic: never reveal whether the username exists.
        raise AuthenticationError("Invalid username or password.")

    user = row_to_dict(row)
    token = generate_token(user)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": _strip_password_hash(user),
    }
