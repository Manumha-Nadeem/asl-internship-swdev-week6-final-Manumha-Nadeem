"""
Book service.

Thin layer between the Flask routes and the real Week 3 BookRepository.
Owns request-shape validation (is the JSON body well-formed?) and hands
business validation (is this ISBN valid? is total_copies positive?) to
the existing utils.validators functions, exactly as main.py's CLI does.
"""

import sqlite3

from repositories.book_repository import BookRepository
from utils.exceptions import BusinessRuleError
from utils.validators import (
    require_non_empty,
    require_positive_int,
    validate_isbn,
)
from api.serializers import row_to_dict, rows_to_list

books = BookRepository()


def create_book(data: dict) -> dict:
    isbn = validate_isbn(data.get("isbn"))
    title = require_non_empty(data.get("title"), "Title")
    author = require_non_empty(data.get("author"), "Author")
    total_copies = require_positive_int(data.get("total_copies"), "total_copies")

    book_id = books.add_book(isbn, title, author, total_copies)
    return row_to_dict(books.get_by_id(book_id))


def get_book(book_id: int) -> dict:
    return row_to_dict(books.get_by_id(book_id))


def list_books(search: str = None, order_by: str = "title") -> list:
    return rows_to_list(books.list_all(search_term=search, order_by=order_by))


def update_book(book_id: int, data: dict) -> dict:
    # Week 3's update_book only supports title/author -- total_copies is
    # managed exclusively via borrow/return, by design. We surface that
    # as a clean 409 instead of silently ignoring the field, so API
    # clients get an explicit signal rather than a confusing no-op.
    if "total_copies" in data:
        raise BusinessRuleError(
            "total_copies cannot be updated directly; it changes only "
            "through borrow/return operations."
        )
    title = data.get("title")
    author = data.get("author")
    if title is not None:
        title = require_non_empty(title, "Title")
    if author is not None:
        author = require_non_empty(author, "Author")

    books.update_book(book_id, title=title, author=author)
    return row_to_dict(books.get_by_id(book_id))


def delete_book(book_id: int) -> None:
    try:
        books.delete_book(book_id)
    except sqlite3.IntegrityError as exc:
        # Bug found during integration: Week 3's delete_book only checks
        # for *active* loans, but the schema's loans.book_id FK is
        # ON DELETE RESTRICT for ANY loan row (active or returned), so
        # deleting a book with returned-loan history raised an
        # unhandled sqlite3.IntegrityError -> 500. We translate it into
        # a clean 409 here at the API layer without touching the Week 3
        # delete_book method itself.
        raise BusinessRuleError(
            "Cannot delete this book: it has loan history (active or "
            "past) referencing it."
        ) from exc
