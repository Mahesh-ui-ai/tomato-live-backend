
from datetime import datetime, timezone, timedelta
from math import radians, sin, cos, sqrt, atan2

from app.models.restaurant import Restaurant
from app.models.rider import Rider
from app.models.rider_offer import RiderOffer, OfferStatus
from app.models.order import Order, OrderStatus


# Calculate distance between two GPS coordinates
def calculate_distance(lat1, lon1, lat2, lon2):
    earth_radius = 6371

    lat1, lon1, lat2, lon2 = map(
        radians, (lat1, lon1, lat2, lon2)
    )

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        sin(dlat / 2) ** 2
        + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    )

    c = 2 * atan2(sqrt(a), sqrt(1 - a))

    return earth_radius * c


# Find the nearest eligible rider
def find_nearest_rider(db, order, excluded_rider_ids=None):

    excluded_rider_ids = excluded_rider_ids or set()
    now = datetime.now(timezone.utc)

    restaurant = db.query(Restaurant).filter(
        Restaurant.id == order.restaurant_id
    ).first()

    if restaurant is None:
        raise ValueError("Restaurant not found")

    if (
        restaurant.latitude is None
        or restaurant.longitude is None
    ):
        raise ValueError("Restaurant location is missing")

    riders = db.query(Rider).filter(
        Rider.is_available == True,
        Rider.latitude.isnot(None),
        Rider.longitude.isnot(None)
    ).all()

    eligible_riders = []

    for rider in riders:

        # Skip riders who already received an offer
        if rider.id in excluded_rider_ids:
            continue

        # Check last location update
        if rider.last_location_at is None:
            continue

        last_update = rider.last_location_at

        if last_update.tzinfo is None:
            last_update = last_update.replace(
                tzinfo=timezone.utc
            )

        # Rider must have updated location within 60 seconds
        if now - last_update > timedelta(seconds=60):
            continue

        # Check rider capacity
        if rider.active_order_count >= rider.capacity:
            continue

        # Calculate distance from restaurant
        distance = calculate_distance(
            restaurant.latitude,
            restaurant.longitude,
            rider.latitude,
            rider.longitude
        )

        # Only riders within 10 km
        if distance > 10:
            continue

        eligible_riders.append((distance, rider))

    if not eligible_riders:
        return None

    # Select nearest rider
    nearest_rider = min(
        eligible_riders,
        key=lambda item: item[0]
    )

    return nearest_rider[1]


# Create a 30-second rider offer
def create_rider_offer(db, order, rider):

    expires_at = datetime.now(timezone.utc) + timedelta(
        seconds=30
    )

    offer = RiderOffer(
        order_id=order.id,
        rider_id=rider.id,
        status=OfferStatus.PENDING,
        expires_at=expires_at
    )

    db.add(offer)
    db.flush()

    return offer


# Dispatch a READY order to the nearest eligible rider
def dispatch_order(db, order_id):

    now = datetime.now(timezone.utc)

    # Lock order to prevent concurrent dispatch
    order = db.query(Order).filter(
        Order.id == order_id
    ).with_for_update().first()

    if order is None:
        raise ValueError("Order not found")

    # Dispatch only READY orders
    if order.status != OrderStatus.READY:
        return None

    # Do not dispatch an already assigned order
    if order.rider_id is not None:
        return None

    # Check existing pending offer
    pending_offer = db.query(RiderOffer).filter(
        RiderOffer.order_id == order.id,
        RiderOffer.status == OfferStatus.PENDING
    ).with_for_update().first()

    if pending_offer:

        expires_at = pending_offer.expires_at

        # Handle timezone-naive timestamps
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(
                tzinfo=timezone.utc
            )

        # Return existing offer if it has not expired
        if expires_at > now:
            return pending_offer

        # Expire old offer
        pending_offer.status = OfferStatus.EXPIRED
        db.flush()

    # Find riders who already received an offer
    previous_offers = db.query(
        RiderOffer.rider_id
    ).filter(
        RiderOffer.order_id == order.id
    ).all()

    excluded_rider_ids = {
        rider_id for (rider_id,) in previous_offers
    }

    # Find next eligible rider
    rider = find_nearest_rider(
        db,
        order,
        excluded_rider_ids
    )

    if rider is None:
        return None

    # Create a new offer
    offer = create_rider_offer(
        db,
        order,
        rider
    )

    return offer
