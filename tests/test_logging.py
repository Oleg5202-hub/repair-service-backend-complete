def test_login_logging(client, db_session):
    client.post("/register", json={"email":"log@test.com","password":"1234"})
    response = client.post("/login", json={"email":"log@test.com","password":"1234"})
    assert response.status_code == 200
    logs = db_session.execute("SELECT * FROM logs WHERE action='login' AND user_email='log@test.com'").fetchall()
    assert len(logs) == 1

def test_logout_logging(client, db_session):
    client.post("/register", json={"email":"out@test.com","password":"1234"})
    client.post("/login", json={"email":"out@test.com","password":"1234"})
    response = client.post("/logout", json={"email":"out@test.com"})
    assert response.status_code == 200
    logs = db_session.execute("SELECT * FROM logs WHERE action='logout' AND user_email='out@test.com'").fetchall()
    assert len(logs) == 1
