from flask import Blueprint, request, jsonify

from api.auth import token_required, roles_required
from api.services import loan_service

loans_bp = Blueprint("loans", __name__)

# Borrow/return are everyday actions any authenticated user (admin or
# member) can perform. The cross-library reports are staff-only.


@loans_bp.route("/borrow", methods=["POST"])
@token_required
def borrow():
    data = request.get_json(force=True, silent=True) or {}
    loan = loan_service.borrow_book(data)
    return jsonify(loan), 201


@loans_bp.route("/<int:loan_id>/return", methods=["POST"])
@token_required
def return_loan(loan_id):
    loan = loan_service.return_loan(loan_id)
    return jsonify(loan), 200


@loans_bp.route("/<int:loan_id>", methods=["GET"])
@token_required
def get_loan(loan_id):
    return jsonify(loan_service.get_loan(loan_id)), 200


@loans_bp.route("", methods=["GET"])
@token_required
def list_loans():
    status = request.args.get("status")
    return jsonify(loan_service.list_loans(status=status)), 200


@loans_bp.route("/reports/active", methods=["GET"])
@roles_required("admin")
def active_report():
    return jsonify(loan_service.active_loans_report()), 200


@loans_bp.route("/reports/overdue", methods=["GET"])
@roles_required("admin")
def overdue_report():
    return jsonify(loan_service.overdue_loans_report()), 200
