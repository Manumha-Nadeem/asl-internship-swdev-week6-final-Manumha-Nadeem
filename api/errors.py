"""
Central error handling for the API.

The Week 3 repositories raise a small, well-defined exception hierarchy
(utils.exceptions.LibraryError and its subclasses). This module maps
each of those to the correct HTTP status code, so routes never need
their own try/except blocks for business-rule errors -- they just let
exceptions propagate and Flask's error handlers (registered in
api/__init__.py) do the translation into clean JSON responses.
"""

import sqlite3

from utils.exceptions import (
    ValidationError,
    NotFoundError,
    DuplicateError,
    BusinessRuleError,
    AuthenticationError,
    AuthorizationError,
    LibraryError,
)

# Order matters only for readability here; Flask dispatches by exact
# exception class via register_error_handler, using MRO.
STATUS_MAP = {
    ValidationError: 400,
    NotFoundError: 404,
    DuplicateError: 409,
    BusinessRuleError: 409,
    AuthenticationError: 401,
    AuthorizationError: 403,
    LibraryError: 400,
}


def register_error_handlers(app):
    from flask import jsonify

    def make_handler(status_code):
        def handler(err):
            return jsonify({"error": type(err).__name__, "message": str(err)}), status_code
        return handler

    for exc_type, status_code in STATUS_MAP.items():
        app.register_error_handler(exc_type, make_handler(status_code))

    @app.errorhandler(sqlite3.IntegrityError)
    def handle_integrity_error(err):
        # Catch-all for FK / constraint violations that a repository
        # method didn't already translate into a LibraryError (see the
        # delete_book / delete_member fix in the loan-history bug notes
        # in the README -- this is the safety net, not the primary fix).
        return (
            jsonify({
                "error": "IntegrityError",
                "message": "The request violates a database constraint "
                           "(e.g. related records still exist).",
            }),
            409,
        )

    @app.errorhandler(404)
    def handle_404(err):
        return jsonify({"error": "NotFound", "message": "Resource or route not found."}), 404

    @app.errorhandler(405)
    def handle_405(err):
        return jsonify({"error": "MethodNotAllowed", "message": str(err)}), 405

    @app.errorhandler(500)
    def handle_500(err):
        return jsonify({"error": "InternalServerError", "message": "Something went wrong."}), 500
