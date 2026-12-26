
import uuid
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_create_order_idempotency():
    unique_id = str(uuid.uuid4())[:8]
    email = f"order_{unique_id}@example.com"

    # Register customer
    register = client.post("/api/auth/register", json={
        "full_name": "Order Test Customer",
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

    headers = {
        "Authorization": f"Bearer {token}",
        "Idempotency-Key": f"order-test-{unique_id}"
    }

    payload = {
        "restaurant_id": 2,
        "total": 350,
        "delivery_latitude": 15.5057,
        "delivery_longitude": 80.0499
    }

    # First request
    first = client.post(
        "/api/orders",
        headers=headers,
        json=payload
    )
    assert first.status_code == 201

    # Submit the exact same request again
    second = client.post(
        "/api/orders",
        headers=headers,
        json=payload
    )

    assert second.status_code in (200, 201)
    assert second.json()["id"] == first.json()["id"]



def test_create_order_without_token():
    response = client.post(
        "/api/orders",
        headers={
            "Idempotency-Key": "unauthorized-test-001"
        },
        json={
            "restaurant_id": 2,
            "total": 350,
            "delivery_latitude": 15.5057,
            "delivery_longitude": 80.0499
        }
    )

    assert response.status_code == 401

