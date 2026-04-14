import requests
import jwt
import pytest

import sys
import os

parent_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.append(parent_dir)

from config import Config

URL = "http://localhost:5000"
user_credentials = {
    "username": "username1",
    "password": "password1"
}

user_header = {
    "Accept": "application/json",
    "Content-type": "application/json"
}

def dummy_register():
    response = requests.post(URL + "/auth/register", json=user_credentials, headers=user_header)
    return response.status_code

def dummy_login():
    response = requests.post(URL + "/auth/login", json=user_credentials, headers=user_header)
    return response.status_code, response.json()

@pytest.fixture
def setup():
    """
    Register user
    """
    dummy_register()


def test_dup_rego():
    """
    Test the status code of registering with a used username
    """
    status_code = dummy_register()
    assert status_code == 409

def test_login_normal():
    """
    Test that registration worked and that login will return token and 200
    """
    status_code, response_body = dummy_login()
    assert status_code == 200
    assert response_body.get("token") is not None
    jwt.decode(
        response_body.get("token"),
        Config.JWT_SECRET_KEY,
        algorithms="HS256"
    )
