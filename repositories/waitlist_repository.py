"""Data-access layer for the `waiting_list` table.

FIFO ordering is preserved by always reading/writing in `id` order
(the autoincrement id is monotonic and paired with a timestamp column,
so two requests in the same second still resolve deterministically).
"""

import logging

from database.connection import get_connection
from utils.exceptions import NotFoundError, BusinessRuleError

logger = logging.getLogger("library.repositories.waitlist")


class WaitlistRepository:

    def add_to_waitlist(self, book_id: int, member_id: int) -> int:
        with get_connection() as conn:
            book = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if book is None:
                raise NotFoundError(f"No book found with id {book_id}.")
            if book["available_copies"] > 0:
                raise BusinessRuleError(
                    "This book currently has available copies — borrow it directly "
                    "instead of joining the waiting list."
                )
            existing = conn.execute(
                """SELECT id FROM waiting_list
                   WHERE book_id = ? AND member_id = ? AND fulfilled = 0""",
                (book_id, member_id),
            ).fetchone()
            if existing:
                raise BusinessRuleError("This member is already on the waiting list for this book.")

            cur = conn.execute(
                "INSERT INTO waiting_list (book_id, member_id) VALUES (?, ?)",
                (book_id, member_id),
            )
            entry_id = cur.lastrowid
            logger.info("Added waitlist entry id=%s book_id=%s member_id=%s",
                        entry_id, book_id, member_id)
            return entry_id

    def next_in_line(self, book_id: int):
        """Return the earliest unfulfilled waiting-list entry for a book (FIFO)."""
        sql = """
            SELECT waiting_list.*, members.name AS member_name
            FROM waiting_list
            JOIN members ON members.id = waiting_list.member_id
            WHERE waiting_list.book_id = ? AND waiting_list.fulfilled = 0
            ORDER BY waiting_list.id ASC
            LIMIT 1
        """
        with get_connection() as conn:
            return conn.execute(sql, (book_id,)).fetchone()

    def mark_fulfilled(self, entry_id: int):
        with get_connection() as conn:
            conn.execute(
                "UPDATE waiting_list SET fulfilled = 1 WHERE id = ?", (entry_id,)
            )
        logger.info("Waitlist entry fulfilled id=%s", entry_id)

    def list_for_book(self, book_id: int):
        sql = """
            SELECT waiting_list.*, members.name AS member_name
            FROM waiting_list
            JOIN members ON members.id = waiting_list.member_id
            WHERE waiting_list.book_id = ? AND waiting_list.fulfilled = 0
            ORDER BY waiting_list.id ASC
        """
        with get_connection() as conn:
            return conn.execute(sql, (book_id,)).fetchall()
