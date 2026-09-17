import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'your_secret_key'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///repair_service.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    TELEGRAM_BOT_TOKEN = "8669054308:AAFnNP3twuHKpLdiEogfBd2D7FjT7zhiWEw"
    TELEGRAM_CHAT_ID = "6827545517"
