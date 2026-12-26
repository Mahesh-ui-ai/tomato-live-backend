from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field
from app.models.order import OrderStatus


class OrderCreate(BaseModel):
    restaurant_id: int
    total: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    delivery_latitude: float = Field(ge=-90, le=90)
    delivery_longitude: float = Field(ge=-180, le=180)


class OrderRead(BaseModel):
    id: int
    customer_id: int
    restaurant_id: int
    rider_id: int | None
    status: OrderStatus
    total: Decimal

    model_config = ConfigDict(from_attributes=True)

class OrderStatusUpdate(BaseModel):
    status: OrderStatus