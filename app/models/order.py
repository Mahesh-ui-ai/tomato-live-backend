import enum

from sqlalchemy import (
    Column, Integer, Float, String,
    DateTime, ForeignKey, Enum,
    Numeric, func
)

from app.db.database import Base


class OrderStatus(str, enum.Enum):
    PLACED = "PLACED"
    ACCEPTED = "ACCEPTED"
    READY = "READY"
    PICKED_UP = "PICKED_UP"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)

    customer_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    restaurant_id = Column(Integer, ForeignKey("restaurants.id"), nullable=False)

    rider_id = Column(Integer, ForeignKey("riders.id"), nullable=True)

    status = Column(
        Enum(OrderStatus, name="order_status"),
        default=OrderStatus.PLACED,
        nullable=False
    )

    total = Column(Numeric(10, 2), nullable=False)

    delivery_latitude = Column(Float, nullable=False)

    delivery_longitude = Column(Float, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )