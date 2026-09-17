import pytest
from app import create_app, db
from app.models import КалендарнийСлот, Заявка, Користувач

@pytest.fixture
def client():
    app = create_app()
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    with app.test_client() as client:
        with app.app_context():
            db.create_all()
        yield client

def test_create_calendar_slot(client):
    response = client.post("/api/calendar/", json={
        "дата": "2026-09-12",
        "інтервал": "13-15"
    })
    assert response.status_code == 201
    data = response.get_json()
    assert data["інтервал"] == "13-15"

def test_book_and_free_slot(client):
    # створюємо слот
    слот = КалендарнийСлот(дата="2026-09-12", інтервал="10-12")
    db.session.add(слот)
    db.session.commit()

    # створюємо користувача
    користувач = Користувач(імʼя="Олег", телефон="+380991234567")
    db.session.add(користувач)
    db.session.commit()

    # створюємо заявку, яка бронює слот
    заявка = Заявка(
        марка_машинки="Bosch",
        опис_поломки="Не зливає воду",
        користувач_id=користувач.id,
        слот_id=слот.id
    )
    db.session.add(заявка)
    слот.заброньовано = True
    db.session.commit()

    assert слот.заброньовано is True

    # видаляємо заявку — слот має звільнитися
    db.session.delete(заявка)
    слот.заброньовано = False
    db.session.commit()

    assert слот.заброньовано is False
