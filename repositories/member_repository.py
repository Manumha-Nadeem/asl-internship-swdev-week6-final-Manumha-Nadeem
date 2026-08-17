"""Data-access layer for the `members` table."""

import logging
import sqlite3

from database.connection import get_connection
from utils.exceptions import DuplicateError, NotFoundError, BusinessRuleError

logger = logging.getLogger("library.repositories.members")


class MemberRepository:

    def add_member(self, member_code: str, name: str, email: str) -> int:
        sql = "INSERT INTO members (member_code, name, email) VALUES (?, ?, ?)"
        try:
            with get_connection() as conn:
                cur = conn.execute(sql, (member_code, name, email))
                member_id = cur.lastrowid
                logger.info("Added member id=%s code=%s", member_id, member_code)
                return member_id
        except sqlite3.IntegrityError as exc:
            logger.warning("Duplicate member rejected: code=%s email=%s", member_code, email)
            raise DuplicateError(
                f"A member with code '{member_code}' or email '{email}' already exists."
            ) from exc

    def get_by_id(self, member_id: int) -> sqlite3.Row:
        with get_connection() as conn:
            row = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
        if row is None:
            raise NotFoundError(f"No member found with id {member_id}.")
        return row

    def list_all(self, search_term: str = None):
        if search_term:
            sql = """
                SELECT * FROM members
                WHERE name LIKE ? OR email LIKE ? OR member_code LIKE ?
                ORDER BY name
            """
            like = f"%{search_term}%"
            params = (like, like, like)
        else:
            sql = "SELECT * FROM members ORDER BY name"
            params = ()
        with get_connection() as conn:
            return conn.execute(sql, params).fetchall()

    def update_member(self, member_id: int, name: str = None, email: str = None):
        self.get_by_id(member_id)
        fields, params = [], []
        if name is not None:
            fields.append("name = ?")
            params.append(name)
        if email is not None:
            fields.append("email = ?")
            params.append(email)
        if not fields:
            return
        params.append(member_id)
        sql = f"UPDATE members SET {', '.join(fields)} WHERE id = ?"
        try:
            with get_connection() as conn:
                conn.execute(sql, params)
        except sqlite3.IntegrityError as exc:
            raise DuplicateError(f"Email '{email}' is already used by another member.") from exc
        logger.info("Updated member id=%s", member_id)

    def delete_member(self, member_id: int):
        member = self.get_by_id(member_id)
        with get_connection() as conn:
            active_loans = conn.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE member_id = ? AND status = 'ACTIVE'",
                (member_id,),
            ).fetchone()["c"]
            if active_loans > 0:
                raise BusinessRuleError(
                    f"Cannot delete '{member['name']}': they have active loans."
                )
            conn.execute("DELETE FROM members WHERE id = ?", (member_id,))
        logger.info("Deleted member id=%s", member_id)
