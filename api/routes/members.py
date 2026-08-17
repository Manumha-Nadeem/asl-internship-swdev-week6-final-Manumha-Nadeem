from flask import Blueprint, request, jsonify

from api.auth import roles_required
from api.services import member_service, loan_service

members_bp = Blueprint("members", __name__)

# Member records (names, emails) are only visible/manageable by admins in
# v5 -- there is no "self-service" member account in this system, member
# rows are library patrons managed by staff.


@members_bp.route("", methods=["POST"])
@roles_required("admin")
def create_member():
    data = request.get_json(force=True, silent=True) or {}
    member = member_service.create_member(data)
    return jsonify(member), 201


@members_bp.route("", methods=["GET"])
@roles_required("admin")
def list_members():
    search = request.args.get("search")
    return jsonify(member_service.list_members(search=search)), 200


@members_bp.route("/<int:member_id>", methods=["GET"])
@roles_required("admin")
def get_member(member_id):
    return jsonify(member_service.get_member(member_id)), 200


@members_bp.route("/<int:member_id>", methods=["PATCH"])
@roles_required("admin")
def update_member(member_id):
    data = request.get_json(force=True, silent=True) or {}
    member = member_service.update_member(member_id, data)
    return jsonify(member), 200


@members_bp.route("/<int:member_id>", methods=["DELETE"])
@roles_required("admin")
def delete_member(member_id):
    member_service.delete_member(member_id)
    return "", 204


@members_bp.route("/<int:member_id>/loans", methods=["GET"])
@roles_required("admin")
def member_loans(member_id):
    member_service.get_member(member_id)
    return jsonify(loan_service.list_loans_for_member(member_id)), 200
