from sqlalchemy import (
    Column, Integer, String, DateTime,
    ForeignKey, Enum, UniqueConstraint
)
from sqlalchemy.sql import func
from app.db.database import Base
import enum


class OfferStatus(str, enum.Enum):
    PENDING = "PENDING"
    ACCEPTED = "ACCEPTED"
    EXPIRED = "EXPIRED"
    REJECTED = "REJECTED"


class RiderOffer(Base):
    __tablename__ = "rider_offers"
    __table_args__ = (
        UniqueConstraint(
            "order_id",
            "rider_id",
            name="uq_order_rider_offer"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    order_id = Column(
        Integer,
        ForeignKey("orders.id"),
        nullable=False
    )

    rider_id = Column(
        Integer,
        ForeignKey("riders.id"),
        nullable=False
    )

    status = Column(
        Enum(OfferStatus),
        default=OfferStatus.PENDING,
        nullable=False
    )

    expires_at = Column(
        DateTime(timezone=True),
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

