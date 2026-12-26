
from datetime import datetime, timezone, timedelta
import uuid
from app.services.dispatch_services import dispatch_order
from app.models.rider_offer import OfferStatus

from app.services.dispatch_services import find_nearest_rider
from app.models.user import User, UserRole
from app.models.rider import Rider
from app.models.restaurant import Restaurant
from app.models.order import Order, OrderStatus


def test_find_nearest_eligible_rider(db_session):

    # Prevent previously created test riders from affecting selection
    db_session.query(Rider).update(
        {Rider.is_available: False}
    )

    unique_id = uuid.uuid4().hex[:8]

    # Create restaurant owner
    owner = User(
        full_name="Test Restaurant Owner",
        email=f"owner_{unique_id}@test.com",
        hashed_password="test-hash",
        role=UserRole.RESTAURANT
    )

    # Create customer
    customer = User(
        full_name="Test Customer",
        email=f"customer_{unique_id}@test.com",
        hashed_password="test-hash",
        role=UserRole.CUSTOMER
    )

    # Create five riders
    rider_users = []

    for i in range(5):
        rider_users.append(
            User(
                full_name=f"Test Rider {i + 1}",
                email=f"rider_{i}_{unique_id}@test.com",
                hashed_password="test-hash",
                role=UserRole.RIDER
            )
        )

    db_session.add_all([owner, customer] + rider_users)
    db_session.flush()

    # Create restaurant
    restaurant = Restaurant(
        owner_id=owner.id,
        name="Test Restaurant",
        address="Ongole",
        latitude=15.5057,
        longitude=80.0499
    )

    db_session.add(restaurant)
    db_session.flush()

    # Create READY order
    order = Order(
        customer_id=customer.id,
        restaurant_id=restaurant.id,
        status=OrderStatus.READY,
        total=350,
        delivery_latitude=15.5100,
        delivery_longitude=80.0550
    )

    db_session.add(order)

    now = datetime.now(timezone.utc)

    # Rider 1: nearest and eligible
    nearest_rider = Rider(
        user_id=rider_users[0].id,
        latitude=15.5060,
        longitude=80.0505,
        is_available=True,
        active_order_count=0,
        capacity=2,
        last_location_at=now
    )

    # Rider 2: eligible but farther away
    farther_rider = Rider(
        user_id=rider_users[1].id,
        latitude=15.5100,
        longitude=80.0550,
        is_available=True,
        active_order_count=0,
        capacity=2,
        last_location_at=now
    )

    # Rider 3: unavailable
    unavailable_rider = Rider(
        user_id=rider_users[2].id,
        latitude=15.5058,
        longitude=80.0500,
        is_available=False,
        active_order_count=0,
        capacity=2,
        last_location_at=now
    )

    # Rider 4: capacity is full
    full_rider = Rider(
        user_id=rider_users[3].id,
        latitude=15.5061,
        longitude=80.0506,
        is_available=True,
        active_order_count=2,
        capacity=2,
        last_location_at=now
    )

    # Rider 5: location is outdated
    stale_rider = Rider(
        user_id=rider_users[4].id,
        latitude=15.5062,
        longitude=80.0507,
        is_available=True,
        active_order_count=0,
        capacity=2,
        last_location_at=now - timedelta(minutes=5)
    )

    db_session.add_all([
        nearest_rider,
        farther_rider,
        unavailable_rider,
        full_rider,
        stale_rider
    ])

    db_session.flush()

    # Find the nearest eligible rider
    selected_rider = find_nearest_rider(
        db_session,
        order
    )

    print("Selected rider ID:", selected_rider.id)
    print("Expected rider ID:", nearest_rider.id)

    assert selected_rider is not None
    assert selected_rider.id == nearest_rider.id


def test_dispatch_rejects_rider_outside_10_km(db_session):
    # Disable any existing riders in the test database
    db_session.query(Rider).update(
        {Rider.is_available: False}
    )

    unique_id = uuid.uuid4().hex[:8]

    owner = User(
        full_name="Test Owner",
        email=f"owner_{unique_id}@test.com",
        hashed_password="test-hash",
        role=UserRole.RESTAURANT
    )

    customer = User(
        full_name="Test Customer",
        email=f"customer_{unique_id}@test.com",
        hashed_password="test-hash",
        role=UserRole.CUSTOMER
    )

    rider_user = User(
        full_name="Far Away Rider",
        email=f"rider_{unique_id}@test.com",
        hashed_password="test-hash",
        role=UserRole.RIDER
    )

    db_session.add_all([owner, customer, rider_user])
    db_session.flush()

    restaurant = Restaurant(
        owner_id=owner.id,
        name="Test Restaurant",
        address="Ongole",
        latitude=15.5057,
        longitude=80.0499
    )

    db_session.add(restaurant)
    db_session.flush()

    order = Order(
        customer_id=customer.id,
        restaurant_id=restaurant.id,
        status=OrderStatus.READY,
        total=350,
        delivery_latitude=15.5100,
        delivery_longitude=80.0550
    )

    rider = Rider(
        user_id=rider_user.id,
        latitude=15.7057,
        longitude=80.0499,
        is_available=True,
        active_order_count=0,
        capacity=2,
        last_location_at=datetime.now(timezone.utc)
    )

    db_session.add_all([order, rider])
    db_session.flush()

    selected_rider = find_nearest_rider(
        db_session,
        order
    )

    assert selected_rider is None

def test_dispatch_selects_next_rider_after_rejection(db_session):
    # Disable existing riders to isolate this test
    db_session.query(Rider).update(
        {Rider.is_available: False}
    )

    unique_id = uuid.uuid4().hex[:8]

    # Create users
    owner = User(
        full_name="Restaurant Owner",
        email=f"owner_{unique_id}@test.com",
        hashed_password="test123",
        role=UserRole.RESTAURANT
    )

    customer = User(
        full_name="Customer",
        email=f"customer_{unique_id}@test.com",
        hashed_password="test123",
        role=UserRole.CUSTOMER
    )

    rider_user1 = User(
        full_name="Rider One",
        email=f"rider1_{unique_id}@test.com",
        hashed_password="test123",
        role=UserRole.RIDER
    )

    rider_user2 = User(
        full_name="Rider Two",
        email=f"rider2_{unique_id}@test.com",
        hashed_password="test123",
        role=UserRole.RIDER
    )

    db_session.add_all([
        owner, customer, rider_user1, rider_user2
    ])
    db_session.flush()

    # Create restaurant
    restaurant = Restaurant(
        owner_id=owner.id,
        name="Test Restaurant",
        address="Ongole",
        latitude=15.5057,
        longitude=80.0499
    )

    db_session.add(restaurant)
    db_session.flush()

    # Create READY order
    order = Order(
        customer_id=customer.id,
        restaurant_id=restaurant.id,
        status=OrderStatus.READY,
        total=350,
        delivery_latitude=15.5100,
        delivery_longitude=80.0550
    )

    db_session.add(order)
    db_session.flush()

    now = datetime.now(timezone.utc)

    # Create two eligible riders
    rider1 = Rider(
        user_id=rider_user1.id,
        latitude=15.5060,
        longitude=80.0505,
        is_available=True,
        active_order_count=0,
        capacity=2,
        last_location_at=now
    )

    rider2 = Rider(
        user_id=rider_user2.id,
        latitude=15.5080,
        longitude=80.0520,
        is_available=True,
        active_order_count=0,
        capacity=2,
        last_location_at=now
    )

    db_session.add_all([rider1, rider2])
    db_session.flush()

    # First dispatch: nearest rider should receive the offer
    first_offer = dispatch_order(db_session, order.id)

    assert first_offer is not None
    assert first_offer.rider_id == rider1.id

    # Simulate rider rejecting the offer
    first_offer.status = OfferStatus.REJECTED
    db_session.flush()

    # Second dispatch: previously offered rider must be excluded
    second_offer = dispatch_order(db_session, order.id)

    assert second_offer is not None
    assert second_offer.rider_id == rider2.id
    assert second_offer.rider_id != first_offer.rider_id

def test_dispatch_selects_next_rider_after_offer_expires(db_session):
    db_session.query(Rider).update(
        {Rider.is_available: False}
    )

    unique_id = uuid.uuid4().hex[:8]

    owner = User(
        full_name="Restaurant Owner",
        email=f"owner_{unique_id}@test.com",
        hashed_password="test123",
        role=UserRole.RESTAURANT
    )

    customer = User(
        full_name="Customer",
        email=f"customer_{unique_id}@test.com",
        hashed_password="test123",
        role=UserRole.CUSTOMER
    )

    rider_user1 = User(
        full_name="Rider One",
        email=f"rider1_{unique_id}@test.com",
        hashed_password="test123",
        role=UserRole.RIDER
    )

    rider_user2 = User(
        full_name="Rider Two",
        email=f"rider2_{unique_id}@test.com",
        hashed_password="test123",
        role=UserRole.RIDER
    )

    db_session.add_all([
        owner, customer, rider_user1, rider_user2
    ])
    db_session.flush()

    restaurant = Restaurant(
        owner_id=owner.id,
        name="Test Restaurant",
        address="Ongole",
        latitude=15.5057,
        longitude=80.0499
    )

    db_session.add(restaurant)
    db_session.flush()

    order = Order(
        customer_id=customer.id,
        restaurant_id=restaurant.id,
        status=OrderStatus.READY,
        total=350,
        delivery_latitude=15.5100,
        delivery_longitude=80.0550
    )

    db_session.add(order)
    db_session.flush()

    now = datetime.now(timezone.utc)

    rider1 = Rider(
        user_id=rider_user1.id,
        latitude=15.5060,
        longitude=80.0505,
        is_available=True,
        active_order_count=0,
        capacity=2,
        last_location_at=now
    )

    rider2 = Rider(
        user_id=rider_user2.id,
        latitude=15.5080,
        longitude=80.0520,
        is_available=True,
        active_order_count=0,
        capacity=2,
        last_location_at=now
    )

    db_session.add_all([rider1, rider2])
    db_session.flush()

    # First dispatch
    first_offer = dispatch_order(db_session, order.id)

    assert first_offer is not None
    assert first_offer.rider_id == rider1.id

    # Simulate offer expiry
    first_offer.expires_at = datetime.now(timezone.utc) - timedelta(seconds=5)
    db_session.flush()

    # Dispatch again
    second_offer = dispatch_order(db_session, order.id)

    assert first_offer.status == OfferStatus.EXPIRED
    assert second_offer is not None
    assert second_offer.rider_id == rider2.id
def test_dispatch_does_not_create_duplicate_pending_offer(db_session):
    db_session.query(Rider).update(
        {Rider.is_available: False}
    )

    unique_id = uuid.uuid4().hex[:8]

    owner = User(
        full_name="Restaurant Owner",
        email=f"owner_{unique_id}@test.com",
        hashed_password="test123",
        role=UserRole.RESTAURANT
    )

    customer = User(
        full_name="Customer",
        email=f"customer_{unique_id}@test.com",
        hashed_password="test123",
        role=UserRole.CUSTOMER
    )

    rider_user = User(
        full_name="Rider One",
        email=f"rider_{unique_id}@test.com",
        hashed_password="test123",
        role=UserRole.RIDER
    )

    db_session.add_all([owner, customer, rider_user])
    db_session.flush()

    restaurant = Restaurant(
        owner_id=owner.id,
        name="Test Restaurant",
        address="Ongole",
        latitude=15.5057,
        longitude=80.0499
    )

    db_session.add(restaurant)
    db_session.flush()

    order = Order(
        customer_id=customer.id,
        restaurant_id=restaurant.id,
        status=OrderStatus.READY,
        total=350,
        delivery_latitude=15.5100,
        delivery_longitude=80.0550
    )

    db_session.add(order)
    db_session.flush()

    rider = Rider(
        user_id=rider_user.id,
        latitude=15.5060,
        longitude=80.0505,
        is_available=True,
        active_order_count=0,
        capacity=2,
        last_location_at=datetime.now(timezone.utc)
    )

    db_session.add(rider)
    db_session.flush()

    # First dispatch creates an offer
    first_offer = dispatch_order(db_session, order.id)

    # Second dispatch should return the same pending offer
    second_offer = dispatch_order(db_session, order.id)

    assert first_offer is not None
    assert second_offer is not None
    assert first_offer.id == second_offer.id
    assert second_offer.status == OfferStatus.PENDING