"""Data-access layer for the `books` table.

All SQL for books lives here. Business logic (CLI, reports) calls these
methods and never writes raw SQL itself.
"""

import logging
import sqlite3

from database.connection import get_connection
from utils.exceptions import DuplicateError, NotFoundError, BusinessRuleError

logger = logging.getLogger("library.repositories.books")


class BookRepository:

    def add_book(self, isbn: str, title: str, author: str, total_copies: int) -> int:
        sql = """
            INSERT INTO books (isbn, title, author, total_copies, available_copies)
            VALUES (?, ?, ?, ?, ?)
        """
        try:
            with get_connection() as conn:
                cur = conn.execute(sql, (isbn, title, author, total_copies, total_copies))
                book_id = cur.lastrowid
                logger.info("Added book id=%s isbn=%s title=%r", book_id, isbn, title)
                return book_id
        except sqlite3.IntegrityError as exc:
            logger.warning("Duplicate ISBN rejected: %s", isbn)
            raise DuplicateError(f"A book with ISBN '{isbn}' already exists.") from exc

    def get_by_id(self, book_id: int) -> sqlite3.Row:
        with get_connection() as conn:
            row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
        if row is None:
            raise NotFoundError(f"No book found with id {book_id}.")
        return row

    def find_by_isbn(self, isbn: str):
        with get_connection() as conn:
            return conn.execute("SELECT * FROM books WHERE isbn = ?", (isbn,)).fetchone()

    def list_all(self, search_term: str = None, order_by: str = "title"):
        allowed_columns = {"title", "author", "isbn", "available_copies"}
        if order_by not in allowed_columns:
            order_by = "title"
        if search_term:
            sql = f"""
                SELECT * FROM books
                WHERE title LIKE ? OR author LIKE ? OR isbn LIKE ?
                ORDER BY {order_by}
            """
            like = f"%{search_term}%"
            params = (like, like, like)
        else:
            sql = f"SELECT * FROM books ORDER BY {order_by}"
            params = ()
        with get_connection() as conn:
            return conn.execute(sql, params).fetchall()

    def update_book(self, book_id: int, title: str = None, author: str = None):
        self.get_by_id(book_id)  # raises NotFoundError if missing
        fields, params = [], []
        if title is not None:
            fields.append("title = ?")
            params.append(title)
        if author is not None:
            fields.append("author = ?")
            params.append(author)
        if not fields:
            return
        params.append(book_id)
        sql = f"UPDATE books SET {', '.join(fields)} WHERE id = ?"
        with get_connection() as conn:
            conn.execute(sql, params)
        logger.info("Updated book id=%s", book_id)

    def delete_book(self, book_id: int):
        book = self.get_by_id(book_id)
        with get_connection() as conn:
            active_loans = conn.execute(
                "SELECT COUNT(*) AS c FROM loans WHERE book_id = ? AND status = 'ACTIVE'",
                (book_id,),
            ).fetchone()["c"]
            if active_loans > 0:
                raise BusinessRuleError(
                    f"Cannot delete '{book['title']}': it has active loans."
                )
            conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
        logger.info("Deleted book id=%s", book_id)

    def adjust_available_copies(self, conn, book_id: int, delta: int):
        """Adjust available_copies within an existing connection/transaction.

        Used by LoanRepository so borrow/return share one atomic transaction
        instead of each repository opening its own.
        """
        row = conn.execute(
            "SELECT available_copies FROM books WHERE id = ?", (book_id,)
        ).fetchone()
        if row is None:
            raise NotFoundError(f"No book found with id {book_id}.")
        new_value = row["available_copies"] + delta
        if new_value < 0:
            raise BusinessRuleError("No available copies left to borrow.")
        conn.execute(
            "UPDATE books SET available_copies = ? WHERE id = ?", (new_value, book_id)
        )
