from app.db.database import Base, engine

from app.models.user import User
from app.models.restaurant import Restaurant
from app.models.rider import Rider
from app.models.order import Order
from app.models.idempotency import IdempotencyRecord
from app.models.rider_offer import RiderOffer
from app.models.payment import Payment

Base.metadata.create_all(bind=engine)


def create_tables():
    Base.metadata.create_all(bind=engine)

    print("All database tables created successfully!")


if __name__ == "__main__":
    create_tables()