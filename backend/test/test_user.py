import pytest
import jwt
from config import Config


def test_get_bookmarks_unauthorized(client):
    response = client.get("/user/bookmarks")
    assert response.status_code == 401


def test_get_bookmarks_success(client, app):
    # Register and Login to get a token
    client.post("/auth/register", json={"username": "testuser", "password": "password"})
    login_res = client.post(
        "/auth/login", json={"username": "testuser", "password": "password"}
    )
    token = login_res.get_json()["token"]

    # Call bookmarks
    response = client.get(
        "/user/bookmarks", headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    assert isinstance(response.get_json(), list)
