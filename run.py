from flask import Flask
from app.routes.users import users_bp
from app.routes.requests import requests_bp
from app.database import db

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///repair_service.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db.init_app(app)

app.register_blueprint(users_bp, url_prefix="/api/users")
app.register_blueprint(requests_bp, url_prefix="/api/requests")

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
