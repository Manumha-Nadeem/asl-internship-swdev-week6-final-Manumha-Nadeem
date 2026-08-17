"""Data-access layer for the `loans` table.

Borrowing and returning are multi-step operations (check availability,
update the book's available_copies, insert/update a loan row) and are
each wrapped in a single transaction via get_connection(), so a crash
partway through cannot leave the database in an inconsistent state
(e.g. a book marked unavailable with no matching loan record).
"""

import logging
from datetime import datetime, timedelta

from database.connection import get_connection
from repositories.book_repository import BookRepository
from utils.exceptions import NotFoundError, BusinessRuleError

logger = logging.getLogger("library.repositories.loans")

LOAN_PERIOD_DAYS = 14


class LoanRepository:

    def __init__(self):
        self.books = BookRepository()

    def borrow_book(self, book_id: int, member_id: int) -> int:
        """Borrow a book atomically: validate, decrement copies, insert loan.

        All statements run inside one transaction — if any step fails,
        the whole operation rolls back and no copy count is left decremented
        without a corresponding loan row.
        """
        with get_connection() as conn:
            book = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if book is None:
                raise NotFoundError(f"No book found with id {book_id}.")
            member = conn.execute(
                "SELECT * FROM members WHERE id = ?", (member_id,)
            ).fetchone()
            if member is None:
                raise NotFoundError(f"No member found with id {member_id}.")

            existing = conn.execute(
                """SELECT id FROM loans
                   WHERE book_id = ? AND member_id = ? AND status = 'ACTIVE'""",
                (book_id, member_id),
            ).fetchone()
            if existing:
                raise BusinessRuleError("This member already has this book on loan.")

            if book["available_copies"] <= 0:
                raise BusinessRuleError(
                    f"'{book['title']}' has no available copies. "
                    "Consider adding the member to the waiting list."
                )

            self.books.adjust_available_copies(conn, book_id, -1)

            due_date = (datetime.now() + timedelta(days=LOAN_PERIOD_DAYS)).strftime(
                "%Y-%m-%d %H:%M:%S"
            )
            cur = conn.execute(
                """INSERT INTO loans (book_id, member_id, due_date, status)
                   VALUES (?, ?, ?, 'ACTIVE')""",
                (book_id, member_id, due_date),
            )
            loan_id = cur.lastrowid
            logger.info(
                "Loan created id=%s book_id=%s member_id=%s due=%s",
                loan_id, book_id, member_id, due_date,
            )
            return loan_id

    def return_book(self, loan_id: int):
        """Return a book atomically: mark loan returned, increment copies."""
        with get_connection() as conn:
            loan = conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
            if loan is None:
                raise NotFoundError(f"No loan found with id {loan_id}.")
            if loan["status"] == "RETURNED":
                raise BusinessRuleError("This loan has already been returned.")

            conn.execute(
                """UPDATE loans SET status = 'RETURNED',
                   return_date = datetime('now') WHERE id = ?""",
                (loan_id,),
            )
            self.books.adjust_available_copies(conn, loan["book_id"], +1)
            logger.info("Loan returned id=%s book_id=%s", loan_id, loan["book_id"])
            return loan["book_id"]

    def list_active_loans_report(self):
        """JOIN loans with books and members for a human-readable report."""
        sql = """
            SELECT
                loans.id            AS loan_id,
                books.title         AS book_title,
                books.isbn          AS isbn,
                members.name        AS member_name,
                members.member_code AS member_code,
                loans.borrow_date   AS borrow_date,
                loans.due_date      AS due_date
            FROM loans
            JOIN books   ON books.id = loans.book_id
            JOIN members ON members.id = loans.member_id
            WHERE loans.status = 'ACTIVE'
            ORDER BY loans.due_date
        """
        with get_connection() as conn:
            return conn.execute(sql).fetchall()

    def list_overdue_loans_report(self):
        """Active loans whose due_date has already passed."""
        sql = """
            SELECT
                loans.id            AS loan_id,
                books.title         AS book_title,
                members.name        AS member_name,
                members.email       AS member_email,
                loans.due_date      AS due_date,
                CAST(julianday('now') - julianday(loans.due_date) AS INTEGER) AS days_overdue
            FROM loans
            JOIN books   ON books.id = loans.book_id
            JOIN members ON members.id = loans.member_id
            WHERE loans.status = 'ACTIVE' AND loans.due_date < datetime('now')
            ORDER BY days_overdue DESC
        """
        with get_connection() as conn:
            return conn.execute(sql).fetchall()

    def list_loans_for_member(self, member_id: int):
        sql = """
            SELECT loans.*, books.title AS book_title
            FROM loans JOIN books ON books.id = loans.book_id
            WHERE loans.member_id = ?
            ORDER BY loans.borrow_date DESC
        """
        with get_connection() as conn:
            return conn.execute(sql, (member_id,)).fetchall()

    # --- Additive read methods for Week 4 API -----------------------------
    # The Week 3 CLI never needed a plain get-by-id or list-all for loans
    # (only the report-specific JOIN queries above). These are read-only
    # additions for the REST API's GET endpoints and don't change any
    # existing borrow/return/report behavior.

    def get_by_id(self, loan_id: int):
        sql = """
            SELECT loans.*, books.title AS book_title, members.name AS member_name
            FROM loans
            JOIN books   ON books.id = loans.book_id
            JOIN members ON members.id = loans.member_id
            WHERE loans.id = ?
        """
        with get_connection() as conn:
            row = conn.execute(sql, (loan_id,)).fetchone()
        if row is None:
            raise NotFoundError(f"No loan found with id {loan_id}.")
        return row

    def list_all(self, status: str = None):
        sql = """
            SELECT loans.*, books.title AS book_title, members.name AS member_name
            FROM loans
            JOIN books   ON books.id = loans.book_id
            JOIN members ON members.id = loans.member_id
        """
        params = ()
        if status in ("ACTIVE", "RETURNED"):
            sql += " WHERE loans.status = ?"
            params = (status,)
        sql += " ORDER BY loans.borrow_date DESC"
        with get_connection() as conn:
            return conn.execute(sql, params).fetchall()
