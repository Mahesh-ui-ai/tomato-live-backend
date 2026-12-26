
import uuid

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_register_user():
    email = f"test_customer_{uuid.uuid4().hex[:8]}@example.com"

    response = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test Customer",
            "email": email,
            "password": "TestPassword@123"
        }
    )

    assert response.status_code == 201
    assert response.json()["email"] == email


def test_login_user():
    email = f"test_login_{uuid.uuid4().hex[:8]}@example.com"
    password = "TestPassword@123"

    # Register a user specifically for this login test.
    register_response = client.post(
        "/api/auth/register",
        json={
            "full_name": "Login Test Customer",
            "email": email,
            "password": password
        }
    )

    assert register_response.status_code == 201

    # Login using the newly registered user.
    login_response = client.post(
        "/api/auth/login",
        json={
            "email": email,
            "password": password
        }
    )

    assert login_response.status_code == 200
    assert "access_token" in login_response.json()
