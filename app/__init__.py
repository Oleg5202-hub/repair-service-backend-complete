from flask import Flask
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = 'your_secret_key'
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///repair_service.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    db.init_app(app)

    # створення таблиць при старті
    with app.app_context():
        db.create_all()

    # реєстрація маршрутів
    from app.routes.requests import requests_bp
    from app.routes.users import users_bp
    from app.routes.calendar import calendar_bp

    app.register_blueprint(requests_bp, url_prefix="/api/requests")
    app.register_blueprint(users_bp, url_prefix="/api/users")
    app.register_blueprint(calendar_bp, url_prefix="/api/calendar")

    return app
