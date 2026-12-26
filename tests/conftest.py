
# Load test environment BEFORE importing the application
from dotenv import load_dotenv

load_dotenv(".env.test", override=True)

import pytest

from app.db.database import Base, engine, SessionLocal

# Import models so SQLAlchemy registers their tables
from app.models.user import User
from app.models.restaurant import Restaurant
from app.models.rider import Rider
from app.models.order import Order
from app.models.rider_offer import RiderOffer


@pytest.fixture(scope="session", autouse=True)
def create_test_tables():
    # Create tables only in the configured test database
    Base.metadata.create_all(bind=engine)

    yield


@pytest.fixture
def db_session():
    # Start an isolated transaction for each database test
    connection = engine.connect()
    transaction = connection.begin()

    session = SessionLocal(bind=connection)

    yield session

    session.close()
    transaction.rollback()
    connection.close()
