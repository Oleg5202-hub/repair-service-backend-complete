from datetime import datetime
from flask import Blueprint, request, jsonify
from app.models import КалендарнийСлот, db

calendar_bp = Blueprint("calendar", __name__)

@calendar_bp.route("/", methods=["POST"])
def create_slot():
    дані = request.get_json()
    if not дані.get("дата") or not дані.get("інтервал"):
        return jsonify({"error": "Необхідні поля: дата, інтервал"}), 400

    дата_obj = datetime.strptime(дані["дата"], "%Y-%m-%d").date()
    слот = КалендарнийСлот(дата=дата_obj, інтервал=дані["інтервал"])
    db.session.add(слот)
    db.session.commit()

    return jsonify({
        "id": слот.id,
        "дата": str(слот.дата),
        "інтервал": слот.інтервал
    }), 201
