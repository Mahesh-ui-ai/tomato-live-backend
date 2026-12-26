
import uuid
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_customer_cannot_accept_own_order():
    unique_id = str(uuid.uuid4())[:8]
    email = f"status_{unique_id}@example.com"

    # Register customer
    register = client.post("/api/auth/register", json={
        "full_name": "Status Test Customer",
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

    # Create order
    order = client.post(
        "/api/orders",
        headers={
            "Authorization": f"Bearer {token}",
            "Idempotency-Key": f"status-{unique_id}"
        },
        json={
            "restaurant_id": 2,
            "total": 350,
            "delivery_latitude": 15.5057,
            "delivery_longitude": 80.0499
        }
    )
    assert order.status_code == 201

    order_id = order.json()["id"]

    # Customer attempts to accept their own order
    response = client.post(
        f"/api/orders/{order_id}/status",
        headers={"Authorization": f"Bearer {token}"},
        json={"status": "ACCEPTED"}
    )

    assert response.status_code in (403, 404)


def test_invalid_order_status_transition():
    unique_id = str(uuid.uuid4())[:8]
    email = f"invalid_{unique_id}@example.com"

    # Register customer
    register = client.post("/api/auth/register", json={
        "full_name": "Invalid Status Customer",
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

    # Create order
    order = client.post(
        "/api/orders",
        headers={
            "Authorization": f"Bearer {token}",
            "Idempotency-Key": f"invalid-{unique_id}"
        },
        json={
            "restaurant_id": 2,
            "total": 350,
            "delivery_latitude": 15.5057,
            "delivery_longitude": 80.0499
        }
    )
    assert order.status_code == 201

    order_id = order.json()["id"]

    # Try to move directly to DELIVERED
    response = client.post(
        f"/api/orders/{order_id}/status",
        headers={"Authorization": f"Bearer {token}"},
        json={"status": "DELIVERED"}
    )

    assert response.status_code in (400, 403, 404)

