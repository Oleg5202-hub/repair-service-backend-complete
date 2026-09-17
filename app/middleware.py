import logging
from flask import request, jsonify
import jwt
from functools import wraps
from datetime import datetime, timedelta

logging.basicConfig(filename="logs/app.log", level=logging.INFO)

SECRET_KEY = "your_secret_key"

def log_request():
    logging.info(f"{datetime.utcnow()} {request.method} {request.path}")

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        if "Authorization" in request.headers:
            token = request.headers["Authorization"].split(" ")[1]
        if not token:
            return jsonify({"message": "Token is missing"}), 401
        try:
            data = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
            current_user = data["user_id"]
        except:
            return jsonify({"message": "Token is invalid"}), 401
        return f(current_user, *args, **kwargs)
    return decorated
