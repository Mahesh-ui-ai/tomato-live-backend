
from app.services.dispatch_services import calculate_distance


def test_distance_between_same_coordinates():
    distance = calculate_distance(
        15.5057, 80.0499,
        15.5057, 80.0499
    )

    assert distance == 0


def test_distance_is_calculated_correctly():
    distance = calculate_distance(
        15.5057, 80.0499,
        15.5060, 80.0505
    )

    assert distance > 0
    assert distance < 1


def test_distance_is_symmetric():
    distance_one = calculate_distance(
        15.5057, 80.0499,
        15.5060, 80.0505
    )

    distance_two = calculate_distance(
        15.5060, 80.0505,
        15.5057, 80.0499
    )

    assert abs(distance_one - distance_two) < 0.000001
