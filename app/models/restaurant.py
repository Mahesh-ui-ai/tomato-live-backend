from sqlalchemy import Column, Integer, String, Float, Boolean, ForeignKey

from app.db.database import Base


class Restaurant(Base):
    __tablename__ = "restaurants"

    id = Column(Integer, primary_key=True, index=True)

    owner_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)

    name = Column(String(150), nullable=False)

    address = Column(String(255), nullable=False)

    latitude = Column(Float, nullable=False)

    longitude = Column(Float, nullable=False)

    is_active = Column(Boolean, default=True)