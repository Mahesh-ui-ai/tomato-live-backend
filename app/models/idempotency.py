from sqlalchemy import (
    Column, Integer, String, ForeignKey,
    UniqueConstraint, DateTime, func
)

from app.db.database import Base


class IdempotencyRecord(Base):
    __tablename__ = "idempotency_records"

    id = Column(Integer, primary_key=True, index=True)

    customer_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    key = Column(String(255), nullable=False)

    request_hash = Column(String(64), nullable=False)

    order_id = Column(
        Integer,
        ForeignKey("orders.id"),
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    __table_args__ = (
        UniqueConstraint(
            "customer_id",
            "key",
            name="uq_customer_idempotency_key"
        ),
    )