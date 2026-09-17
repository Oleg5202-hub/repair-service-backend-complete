import pytest
from app import create_app, db
from app.models import Користувач, Заявка, КалендарнийСлот

@pytest.fixture
def client():
    app = create_app()
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    with app.test_client() as client:
        with app.app_context():
            db.create_all()
        yield client

def test_create_request(client):
    слот = КалендарнийСлот(дата="2026-09-10", інтервал="10-12")
    db.session.add(слот)
    db.session.commit()

    response = client.post("/api/requests/", json={
        "імʼя": "Олег",
        "телефон": "+380991234567",
        "марка_машинки": "Samsung",
        "опис_поломки": "Не віджимає",
        "слот_id": слот.id
    })

    assert response.status_code == 201
    data = response.get_json()
    assert "id" in data
