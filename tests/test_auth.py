import pytest

def test_register_and_login(client, db_session):
    response = client.post("/register", json={"email":"user@test.com","password":"1234"})
    assert response.status_code == 201
    response = client.post("/login", json={"email":"user@test.com","password":"1234"})
    assert response.status_code == 200
    data = response.get_json()
    assert "token" in data

def test_login_invalid_credentials(client):
    response = client.post("/login", json={"email":"wrong@test.com","password":"bad"})
    assert response.status_code == 401
