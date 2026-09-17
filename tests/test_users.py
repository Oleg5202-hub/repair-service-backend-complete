import pytest
from app import create_app, db
from app.models import Користувач

@pytest.fixture
def client():
    app = create_app()
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    with app.test_client() as client:
        with app.app_context():
            db.create_all()
        yield client

def test_create_user(client):
    response = client.post("/api/users/", json={
        "імʼя": "Олег",
        "телефон": "+380991234567"
    })
    assert response.status_code == 201
    data = response.get_json()
    assert data["імʼя"] == "Олег"
    assert data["телефон"] == "+380991234567"
