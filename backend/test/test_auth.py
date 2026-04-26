import pytest

def test_register_success(client):
    response = client.post("/auth/register", json={
        "username": "newuser",
        "password": "password123"
    })
    assert response.status_code == 200
    assert "token" in response.get_json()

def test_register_duplicate(client):
    client.post("/auth/register", json={
        "username": "user1",
        "password": "password123"
    })
    response = client.post("/auth/register", json={
        "username": "user1",
        "password": "password123"
    })
    assert response.status_code == 400

def test_login_success(client):
    client.post("/auth/register", json={
        "username": "user1",
        "password": "password123"
    })
    response = client.post("/auth/login", json={
        "username": "user1",
        "password": "password123"
    })
    assert response.status_code == 200
    assert "token" in response.get_json()

def test_login_invalid_credentials(client):
    client.post("/auth/register", json={
        "username": "user1",
        "password": "password123"
    })
    response = client.post("/auth/login", json={
        "username": "user1",
        "password": "wrongpassword"
    })
    assert response.status_code == 401
