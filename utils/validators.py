"""Validation helpers for user-supplied and external data.

Every value that ends up in a SQL statement or business decision passes
through one of these first, so bad input is rejected before it reaches
the database layer.
"""

import re

from utils.exceptions import ValidationError

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
ISBN_RE = re.compile(r"^[0-9Xx-]{5,20}$")


def require_non_empty(value: str, field_name: str) -> str:
    if value is None or not str(value).strip():
        raise ValidationError(f"{field_name} cannot be empty.")
    return str(value).strip()


def require_positive_int(value, field_name: str) -> int:
    try:
        ivalue = int(value)
    except (TypeError, ValueError):
        raise ValidationError(f"{field_name} must be a whole number.")
    if ivalue <= 0:
        raise ValidationError(f"{field_name} must be greater than zero.")
    return ivalue


def require_non_negative_int(value, field_name: str) -> int:
    try:
        ivalue = int(value)
    except (TypeError, ValueError):
        raise ValidationError(f"{field_name} must be a whole number.")
    if ivalue < 0:
        raise ValidationError(f"{field_name} cannot be negative.")
    return ivalue


def validate_email(value: str) -> str:
    value = require_non_empty(value, "Email")
    if not EMAIL_RE.match(value):
        raise ValidationError(f"'{value}' is not a valid email address.")
    return value


def validate_isbn(value: str) -> str:
    value = require_non_empty(value, "ISBN")
    if not ISBN_RE.match(value):
        raise ValidationError(
            f"'{value}' is not a valid ISBN (digits/X/hyphens, 5-20 chars)."
        )
    return value
