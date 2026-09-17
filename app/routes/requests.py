from flask import Blueprint, request, jsonify
from app.database import db
from app.models import Request, CalendarSlot
from app.middleware import token_required, log_request

requests_bp = Blueprint("requests", __name__)

@requests_bp.before_request
def before_request():
    log_request()

@requests_bp.route("/create", methods=["POST"])
@token_required
def create_request(current_user):
    data = request.get_json()
    slot = CalendarSlot.query.get(data["slot_id"])
    if slot is None or slot.is_booked:
        return jsonify({"message": "Slot not available"}), 400
    new_request = Request(
        machine_brand=data["machine_brand"],
        issue_description=data["issue_description"],
        user_id=current_user,
        slot_id=slot.id,
        part=data.get("part")
    )
    slot.is_booked = True
    db.session.add(new_request)
    db.session.commit()
    return jsonify({"message": "Request created successfully"}), 201

@requests_bp.route("/list", methods=["GET"])
@token_required
def list_requests(current_user):
    requests = Request.query.filter_by(user_id=current_user).all()
    output = []
    for r in requests:
        output.append({
            "id": r.id,
            "machine_brand": r.machine_brand,
            "issue_description": r.issue_description,
            "status": r.status,
            "slot_id": r.slot_id,
            "part": r.part
        })
    return jsonify(output), 200

@requests_bp.route("/update/<int:request_id>", methods=["PUT"])
@token_required
def update_request(current_user, request_id):
    req = Request.query.filter_by(id=request_id, user_id=current_user).first()
    if not req:
        return jsonify({"message": "Request not found"}), 404
    data = request.get_json()
    req.machine_brand = data.get("machine_brand", req.machine_brand)
    req.issue_description = data.get("issue_description", req.issue_description)
    req.status = data.get("status", req.status)
    req.part = data.get("part", req.part)
    db.session.commit()
    return jsonify({"message": "Request updated successfully"}), 200

@requests_bp.route("/delete/<int:request_id>", methods=["DELETE"])
@token_required
def delete_request(current_user, request_id):
    req = Request.query.filter_by(id=request_id, user_id=current_user).first()
    if not req:
        return jsonify({"message": "Request not found"}), 404
    slot = CalendarSlot.query.get(req.slot_id)
    if slot:
        slot.is_booked = False
    db.session.delete(req)
    db.session.commit()
    return jsonify({"message": "Request deleted successfully"}), 200
