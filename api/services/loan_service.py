"""
Loan service. Same pattern as book_service.py / member_service.py.

Borrow/return delegate straight to the real Week 3 LoanRepository
transactional methods -- no reimplementation, no shortcuts.
"""

from repositories.loan_repository import LoanRepository
from utils.validators import require_positive_int
from api.serializers import row_to_dict, rows_to_list

loans = LoanRepository()


def borrow_book(data: dict) -> dict:
    book_id = require_positive_int(data.get("book_id"), "book_id")
    member_id = require_positive_int(data.get("member_id"), "member_id")
    loan_id = loans.borrow_book(book_id, member_id)
    return row_to_dict(loans.get_by_id(loan_id))


def return_loan(loan_id: int) -> dict:
    loans.return_book(loan_id)
    return row_to_dict(loans.get_by_id(loan_id))


def get_loan(loan_id: int) -> dict:
    return row_to_dict(loans.get_by_id(loan_id))


def list_loans(status: str = None) -> list:
    return rows_to_list(loans.list_all(status=status))


def list_loans_for_member(member_id: int) -> list:
    return rows_to_list(loans.list_loans_for_member(member_id))


def active_loans_report() -> list:
    return rows_to_list(loans.list_active_loans_report())


def overdue_loans_report() -> list:
    return rows_to_list(loans.list_overdue_loans_report())
