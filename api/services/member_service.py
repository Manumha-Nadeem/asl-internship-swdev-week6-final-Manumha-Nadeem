"""
Member service. Same pattern as book_service.py -- see that file's
docstring for the overall approach.
"""

import sqlite3

from repositories.member_repository import MemberRepository
from utils.exceptions import BusinessRuleError
from utils.validators import require_non_empty, validate_email
from api.serializers import row_to_dict, rows_to_list

members = MemberRepository()


def create_member(data: dict) -> dict:
    member_code = require_non_empty(data.get("member_code"), "member_code")
    name = require_non_empty(data.get("name"), "Name")
    email = validate_email(data.get("email"))

    member_id = members.add_member(member_code, name, email)
    return row_to_dict(members.get_by_id(member_id))


def get_member(member_id: int) -> dict:
    return row_to_dict(members.get_by_id(member_id))


def list_members(search: str = None) -> list:
    return rows_to_list(members.list_all(search_term=search))


def update_member(member_id: int, data: dict) -> dict:
    name = data.get("name")
    email = data.get("email")
    if name is not None:
        name = require_non_empty(name, "Name")
    if email is not None:
        email = validate_email(email)

    members.update_member(member_id, name=name, email=email)
    return row_to_dict(members.get_by_id(member_id))


def delete_member(member_id: int) -> None:
    try:
        members.delete_member(member_id)
    except sqlite3.IntegrityError as exc:
        # Same class of bug as delete_book: Week 3's delete_member only
        # checks for *active* loans, but loans.member_id is also
        # ON DELETE RESTRICT for any loan row. Translated to a clean
        # 409 at the API layer, without touching Week 3's delete_member.
        raise BusinessRuleError(
            "Cannot delete this member: they have loan history (active "
            "or past) referencing them."
        ) from exc
