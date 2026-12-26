
import uuid
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_customer_cannot_update_rider_location():
    unique_id = str(uuid.uuid4())[:8]
    email = f"rider_test_{unique_id}@example.com"

    # Register customer
    register = client.post("/api/auth/register", json={
        "full_name": "Rider Test Customer",
        "email": email,
        "password": "TestPassword@123"
    })
    assert register.status_code == 201

    # Login
    login = client.post("/api/auth/login", json={
        "email": email,
        "password": "TestPassword@123"
    })
    assert login.status_code == 200

    token = login.json()["access_token"]

    # Customer attempts to update rider location
    response = client.post(
        "/api/riders/1/location",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "latitude": 15.5057,
            "longitude": 80.0499
        }
    )

    assert response.status_code == 403
