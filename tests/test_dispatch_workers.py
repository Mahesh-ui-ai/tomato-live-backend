from datetime import datetime, timezone
import uuid

from sqlalchemy.orm import Session

from app.workers.dispatch_workers import dispatch_ready_orders
from app.models.user import User, UserRole
from app.models.restaurant import Restaurant
from app.models.rider import Rider
from app.models.order import Order, OrderStatus
from app.models.rider_offer import RiderOffer, OfferStatus


def test_worker_creates_and_persists_rider_offer(db_session, monkeypatch):
    # Ensure the test starts with no other available riders.
    db_session.query(Rider).update(
        {Rider.is_available: False},
        synchronize_session=False,
    )

    unique_id = uuid.uuid4().hex[:8]
    now = datetime.now(timezone.utc)

    # Create users.
    owner = User(
        full_name=f"Restaurant Owner {unique_id}",
        email=f"owner_{unique_id}@test.com",
        hashed_password="test_password",
        role=UserRole.RESTAURANT,
    )

    customer = User(
        full_name=f"Customer {unique_id}",
        email=f"customer_{unique_id}@test.com",
        hashed_password="test_password",
        role=UserRole.CUSTOMER,
    )

    rider_user = User(
        full_name=f"Rider {unique_id}",
        email=f"rider_{unique_id}@test.com",
        hashed_password="test_password",
        role=UserRole.RIDER,
    )

    db_session.add_all([owner, customer, rider_user])
    db_session.flush()

    # Create restaurant.
    restaurant = Restaurant(
        owner_id=owner.id,
        name=f"Test Restaurant {unique_id}",
        address="Ongole",
        latitude=15.5057,
        longitude=80.0499,
        is_active=True,
    )

    db_session.add(restaurant)
    db_session.flush()

    # Create READY order.
    order = Order(
        customer_id=customer.id,
        restaurant_id=restaurant.id,
        status=OrderStatus.READY,
        total=350,
        delivery_latitude=15.5065,
        delivery_longitude=80.0505,
    )

    db_session.add(order)
    db_session.flush()

    # Create an eligible rider near the restaurant.
    rider = Rider(
        user_id=rider_user.id,
        latitude=15.5060,
        longitude=80.0505,
        is_available=True,
        active_order_count=0,
        capacity=2,
        last_location_at=now,
    )

    db_session.add(rider)
    db_session.flush()

    order_id = order.id
    rider_id = rider.id

    # Use a separate Session joined to the fixture's connection.
    # Savepoints allow worker commits without committing the outer
    # test transaction.
    connection = db_session.connection()

    monkeypatch.setattr(
        "app.workers.dispatch_workers.SessionLocal",
        lambda: Session(
            bind=connection,
            join_transaction_mode="create_savepoint",
        ),
    )

    # Execute the Celery task synchronously.
    dispatch_ready_orders.run()

    # Verify that the worker created the offer.
    offer = (
        db_session.query(RiderOffer)
        .filter(RiderOffer.order_id == order_id)
        .first()
    )

    assert offer is not None
    assert offer.rider_id == rider_id
    assert offer.status == OfferStatus.PENDING