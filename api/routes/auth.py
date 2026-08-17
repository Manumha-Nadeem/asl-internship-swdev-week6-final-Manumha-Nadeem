from flask import Blueprint, request, jsonify, g

from api.auth import token_required
from api.services import auth_service

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(force=True, silent=True) or {}
    user = auth_service.register_user(data)
    return jsonify(user), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(force=True, silent=True) or {}
    result = auth_service.login_user(data)
    return jsonify(result), 200


@auth_bp.route("/me", methods=["GET"])
@token_required
def me():
    # Handy for clients/tests to confirm what a token decodes to without
    # a round-trip through jwt.decode() on their end.
    return jsonify(g.current_user), 200
