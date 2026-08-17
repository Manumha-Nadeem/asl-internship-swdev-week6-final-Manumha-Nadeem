"""
Application factory.

Wires together everything the API needs on top of the Week 3/4 codebase:
- database.connection.init_db() to create tables on first run (same
  function the Week 3 CLI calls -- no schema duplication). The v5
  schema adds a `users` table for authentication (see database/schema.sql).
- utils.logger.setup_logging() -- the same logging config the CLI uses,
  so API requests land in the same logs/library.log file.
- Error handlers that translate the Week 3 LibraryError hierarchy
  (extended in v5 with AuthenticationError/AuthorizationError) into
  HTTP responses (api/errors.py).
- Route blueprints for auth, books, members, and loans. Week 4's global
  X-API-Key `before_request` middleware is gone -- each route now
  declares its own requirement via the @token_required / @roles_required
  decorators in api/auth.py, so read/write and role restrictions can
  differ per endpoint.
"""

import logging

from flask import Flask, jsonify

from database.connection import init_db
from utils.logger import setup_logging

from api.errors import register_error_handlers
from api.routes.auth import auth_bp
from api.routes.books import books_bp
from api.routes.members import members_bp
from api.routes.loans import loans_bp

logger = logging.getLogger("library.api")


def create_app():
    setup_logging()
    init_db()

    app = Flask(__name__)

    register_error_handlers(app)

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(books_bp, url_prefix="/api/books")
    app.register_blueprint(members_bp, url_prefix="/api/members")
    app.register_blueprint(loans_bp, url_prefix="/api/loans")

    @app.route("/health")
    def health():
        return jsonify({"status": "ok"}), 200

    logger.info("Library API app created")
    return app
