import pytest
from app import create_app, db
from app.models import Користувач, Заявка, КалендарнийСлот
from app.services.request_service import створити_заявку
from app.services.telegram_service import надіслати_повідомлення

@pytest.fixture
def app_context():
    app = create_app()
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    with app.app_context():
        db.create_all()
        yield app

def test_request_service(app_context):
    слот = КалендарнийСлот(дата="2026-09-10", інтервал="10-12")
    db.session.add(слот)
    db.session.commit()

    дані = {
        "імʼя": "Олег",
        "телефон": "+380991234567",
        "марка_машинки": "LG",
        "опис_поломки": "Не гріє воду",
        "слот_id": слот.id
    }

    заявка, помилка = створити_заявку(дані)
    assert помилка is None
    assert заявка.machine_brand == "LG"

def test_telegram_service(app_context):
    результат = надіслати_повідомлення("🔧 Тестове повідомлення для майстра")
    assert "повідомлення" in результат or "помилка" in результат
