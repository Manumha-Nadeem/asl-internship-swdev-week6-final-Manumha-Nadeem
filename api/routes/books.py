from flask import Blueprint, request, jsonify

from api.auth import token_required, roles_required
from api.services import book_service

books_bp = Blueprint("books", __name__)


@books_bp.route("", methods=["POST"])
@roles_required("admin")
def create_book():
    data = request.get_json(force=True, silent=True) or {}
    book = book_service.create_book(data)
    return jsonify(book), 201


@books_bp.route("", methods=["GET"])
@token_required
def list_books():
    search = request.args.get("search")
    order_by = request.args.get("order_by", "title")
    return jsonify(book_service.list_books(search=search, order_by=order_by)), 200


@books_bp.route("/<int:book_id>", methods=["GET"])
@token_required
def get_book(book_id):
    return jsonify(book_service.get_book(book_id)), 200


@books_bp.route("/<int:book_id>", methods=["PATCH"])
@roles_required("admin")
def update_book(book_id):
    data = request.get_json(force=True, silent=True) or {}
    book = book_service.update_book(book_id, data)
    return jsonify(book), 200


@books_bp.route("/<int:book_id>", methods=["DELETE"])
@roles_required("admin")
def delete_book(book_id):
    book_service.delete_book(book_id)
    return "", 204
