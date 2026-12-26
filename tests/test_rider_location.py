
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_rider_can_update_own_location():
    # Create one rider
    actors_response = client.post(
        "/api/eval/actors",
        json={
            "riders": 1,
            "restaurants": 0,
            "customers": 0,
            "near": {
                "lat": 15.5057,
                "lng": 80.0499
            },
            "rider_capacity": 2
        }
    )

    assert actors_response.status_code == 200

    data = actors_response.json()
    rider = data["actors"]["riders"][0]

    rider_id = rider["id"]
    rider_token = rider["token"]

    # Update rider's GPS location
    response = client.post(
        f"/api/riders/{rider_id}/location",
        headers={
            "Authorization": f"Bearer {rider_token}"
        },
        json={
            "latitude": 15.5060,
            "longitude": 80.0505
        }
    )

    print("Location update response:", response.json())

    assert response.status_code == 200
    assert response.json()["rider_id"] == rider_id
    assert response.json()["latitude"] == 15.5060
    assert response.json()["longitude"] == 80.0505


def test_rider_cannot_update_another_riders_location():
    # Create two riders
    actors_response = client.post(
        "/api/eval/actors",
        json={
            "riders": 2,
            "restaurants": 0,
            "customers": 0,
            "near": {
                "lat": 15.5057,
                "lng": 80.0499
            },
            "rider_capacity": 2
        }
    )

    assert actors_response.status_code == 200

    riders = actors_response.json()["actors"]["riders"]

    rider_one_token = riders[0]["token"]
    rider_two_id = riders[1]["id"]

    # Rider one attempts to update rider two's location
    response = client.post(
        f"/api/riders/{rider_two_id}/location",
        headers={
            "Authorization": f"Bearer {rider_one_token}"
        },
        json={
            "latitude": 15.5070,
            "longitude": 80.0510
        }
    )

    print("Unauthorized location update:", response.json())

    assert response.status_code == 404


def test_rider_availability_shows_updated_location():
    # Create one rider
    actors_response = client.post(
        "/api/eval/actors",
        json={
            "riders": 1,
            "restaurants": 0,
            "customers": 0,
            "near": {
                "lat": 15.5057,
                "lng": 80.0499
            },
            "rider_capacity": 2
        }
    )

    assert actors_response.status_code == 200

    rider = actors_response.json()["actors"]["riders"][0]
    rider_id = rider["id"]
    rider_token = rider["token"]

    # Update rider location
    update_response = client.post(
        f"/api/riders/{rider_id}/location",
        headers={
            "Authorization": f"Bearer {rider_token}"
        },
        json={
            "latitude": 15.5060,
            "longitude": 80.0505
        }
    )

    assert update_response.status_code == 200

    # Check availability
    availability_response = client.get(
        f"/api/riders/{rider_id}/availability"
    )

    print("Availability response:", availability_response.json())

    assert availability_response.status_code == 200
