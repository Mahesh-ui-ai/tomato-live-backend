from sqlalchemy import (
    Column, Integer, Float, Boolean,
    DateTime, ForeignKey, func
)

from app.db.database import Base


class Rider(Base):
    __tablename__ = "riders"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)

    latitude = Column(Float, nullable=True)

    longitude = Column(Float, nullable=True)

    is_available = Column(Boolean, default=True)

    active_order_count = Column(Integer, default=0)

    capacity = Column(Integer, default=2)

    last_location_at = Column(DateTime(timezone=True), nullable=True)