"""Application-specific exceptions.

Keeping these separate from raw sqlite3 exceptions lets the CLI layer
catch a small, predictable set of errors and show controlled messages
instead of raw tracebacks, while repositories still log the underlying
sqlite3 error for debugging.
"""


class LibraryError(Exception):
    """Base class for all expected, user-facing application errors."""


class ValidationError(LibraryError):
    """Raised when user-supplied input fails validation."""


class NotFoundError(LibraryError):
    """Raised when a requested book/member/loan does not exist."""


class DuplicateError(LibraryError):
    """Raised when a UNIQUE constraint would be violated (ISBN, email...)."""


class BusinessRuleError(LibraryError):
    """Raised when an operation violates a business rule (e.g. no copies left)."""


class AuthenticationError(LibraryError):
    """Raised when login credentials are missing, malformed, or invalid."""


class AuthorizationError(LibraryError):
    """Raised when an authenticated user's role doesn't permit an action."""
