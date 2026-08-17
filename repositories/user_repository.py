"""Data-access layer for the `users` table (new in Week 5)."""

import logging
import sqlite3

from database.connection import get_connection
from utils.exceptions import DuplicateError, NotFoundError

logger = logging.getLogger("library.repositories.users")


class UserRepository:

    def add_user(self, username: str, email: str, password_hash: str, role: str) -> int:
        sql = (
            "INSERT INTO users (username, email, password_hash, role) "
            "VALUES (?, ?, ?, ?)"
        )
        try:
            with get_connection() as conn:
                cur = conn.execute(sql, (username, email, password_hash, role))
                user_id = cur.lastrowid
                logger.info("Registered user id=%s username=%s role=%s", user_id, username, role)
                return user_id
        except sqlite3.IntegrityError as exc:
            logger.warning("Duplicate user rejected: username=%s email=%s", username, email)
            raise DuplicateError(
                f"A user with username '{username}' or email '{email}' already exists."
            ) from exc

    def get_by_id(self, user_id: int) -> sqlite3.Row:
        with get_connection() as conn:
            row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if row is None:
            raise NotFoundError(f"No user found with id {user_id}.")
        return row

    def get_by_username(self, username: str):
        """Returns None (not NotFoundError) so login can give one generic
        'invalid credentials' message without leaking whether the
        username exists."""
        with get_connection() as conn:
            return conn.execute(
                "SELECT * FROM users WHERE username = ?", (username,)
            ).fetchone()
