import hashlib
import json
import asyncio
from fastapi.responses import StreamingResponse
from app.services.dispatch_services import calculate_distance

from fastapi import (
    APIRouter, Depends, Header,
    HTTPException, status
)

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.db.database import get_db
from app.models.rider import Rider
from app.models.user import User, UserRole
from app.models.order import Order, OrderStatus
from app.models.restaurant import Restaurant
from app.models.idempotency import IdempotencyRecord

from app.schemas.order import OrderCreate, OrderRead
from app.core.dependencies import get_current_user, require_roles


router = APIRouter(
    prefix="/api/orders",
    tags=["Orders"]
)

@router.post(
    "",
    response_model=OrderRead,
    status_code=status.HTTP_201_CREATED
)
def create_order(
    order_data: OrderCreate,
    idempotency_key: str = Header(
        ...,
        alias="Idempotency-Key"
    ),
    current_user: User = Depends(
        require_roles(UserRole.CUSTOMER)
    ),
    db: Session = Depends(get_db)
):

    if not idempotency_key.strip():
        raise HTTPException(
            status_code=400,
            detail="Idempotency-Key cannot be empty"
        )

    # Create a consistent hash of the request
    request_json = json.dumps(
        order_data.model_dump(mode="json"),
        sort_keys=True
    )

    request_hash = hashlib.sha256(
        request_json.encode()
    ).hexdigest()

    # Check whether this request was already processed
    existing = db.query(IdempotencyRecord).filter(
        IdempotencyRecord.customer_id == current_user.id,
        IdempotencyRecord.key == idempotency_key
    ).first()

    if existing:
        if existing.request_hash != request_hash:
            raise HTTPException(
                status_code=409,
                detail="Idempotency key reused with different request"
            )

        return db.query(Order).filter(
            Order.id == existing.order_id
        ).first()

    # Verify restaurant exists
    restaurant = db.query(Restaurant).filter(
        Restaurant.id == order_data.restaurant_id,
        Restaurant.is_active == True
    ).first()

    if not restaurant:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    # Create the order
    new_order = Order(
        customer_id=current_user.id,
        restaurant_id=order_data.restaurant_id,
        total=order_data.total,
        delivery_latitude=order_data.delivery_latitude,
        delivery_longitude=order_data.delivery_longitude,
        status=OrderStatus.PLACED
    )

    try:
        db.add(new_order)
        db.flush()

        record = IdempotencyRecord(
            customer_id=current_user.id,
            key=idempotency_key,
            request_hash=request_hash,
            order_id=new_order.id
        )

        db.add(record)
        db.commit()
        db.refresh(new_order)

        return new_order

    except IntegrityError:
        db.rollback()

        # Another identical request may have won the race
        existing = db.query(IdempotencyRecord).filter(
            IdempotencyRecord.customer_id == current_user.id,
            IdempotencyRecord.key == idempotency_key
        ).first()

        if existing:
            if existing.request_hash != request_hash:
                raise HTTPException(
                    status_code=409,
                    detail="Idempotency key reused with different request"
                )

            return db.query(Order).filter(
                Order.id == existing.order_id
            ).first()

        raise HTTPException(
            status_code=409,
            detail="Request conflict. Please retry."
        )

from app.schemas.order import OrderStatusUpdate
from app.services.order_service import can_update_order_status, validate_status_transition


@router.post("/{order_id}/status", response_model=OrderRead)
def update_order_status(
    order_id: int,
    status_data: OrderStatusUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    order = db.query(Order).filter(
        Order.id == order_id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    # Check who owns the order
    if current_user.role == UserRole.CUSTOMER:
        if order.customer_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="You cannot update this order"
            )

    elif current_user.role == UserRole.RESTAURANT:
        restaurant = db.query(Restaurant).filter(
            Restaurant.id == order.restaurant_id,
            Restaurant.owner_id == current_user.id
        ).first()

        if not restaurant:
            raise HTTPException(
                status_code=403,
                detail="You do not own this restaurant"
            )

    elif current_user.role == UserRole.RIDER:
        rider = db.query(Rider).filter(
            Rider.user_id == current_user.id,
            Rider.id == order.rider_id
        ).first()

        if not rider:
            raise HTTPException(
                status_code=403,
                detail="This order is not assigned to you"
            )

    elif current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=403,
            detail="Permission denied"
        )

    # Check permitted role transition
    if not can_update_order_status(
        current_user.role,
        order.status,
        status_data.status
    ):
        raise HTTPException(
            status_code=403,
            detail="Your role cannot perform this status update"
        )

    # Validate order lifecycle
    validate_status_transition(
        order.status,
        status_data.status
    )

    order.status = status_data.status

    db.commit()
    db.refresh(order)

    return order

@router.get("/{order_id}", response_model=OrderRead)
def get_order(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    order = db.query(Order).filter(
        Order.id == order_id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    # Check order ownership and access permissions
    if current_user.role == UserRole.CUSTOMER:
        if order.customer_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="You cannot view this order"
            )

    elif current_user.role == UserRole.RESTAURANT:
        restaurant = db.query(Restaurant).filter(
            Restaurant.id == order.restaurant_id,
            Restaurant.owner_id == current_user.id
        ).first()

        if not restaurant:
            raise HTTPException(
                status_code=403,
                detail="You do not own this restaurant"
            )

    elif current_user.role == UserRole.RIDER:
        rider = db.query(Rider).filter(
            Rider.user_id == current_user.id,
            Rider.id == order.rider_id
        ).first()

        if not rider:
            raise HTTPException(
                status_code=403,
                detail="This order is not assigned to you"
            )

    elif current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=403,
            detail="Permission denied"
        )

    return order

@router.get("/{order_id}/track")
async def track_order(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    order = db.query(Order).filter(
        Order.id == order_id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    # Check who can track this order
    if current_user.role == UserRole.CUSTOMER:
        if order.customer_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="You cannot track this order"
            )

    elif current_user.role == UserRole.RESTAURANT:
        restaurant = db.query(Restaurant).filter(
            Restaurant.id == order.restaurant_id,
            Restaurant.owner_id == current_user.id
        ).first()

        if not restaurant:
            raise HTTPException(
                status_code=403,
                detail="You cannot track this order"
            )

    elif current_user.role == UserRole.RIDER:
        rider = db.query(Rider).filter(
            Rider.user_id == current_user.id,
            Rider.id == order.rider_id
        ).first()

        if not rider:
            raise HTTPException(
                status_code=403,
                detail="You cannot track this order"
            )

    elif current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=403,
            detail="Permission denied"
        )

    async def event_generator():
        last_status = None

        while True:
            db.refresh(order)

            current_status = order.status.value

            if current_status != last_status:
                event_data = {
                    "order_id": order.id,
                    "status": current_status
                }

                yield (
                    "event: order_update\n"
                    f"data: {json.dumps(event_data)}\n\n"
                )

                last_status = current_status

            if current_status in [
                "DELIVERED",
                "CANCELLED"
            ]:
                break

            await asyncio.sleep(3)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive"
        }
    )

@router.get("/{order_id}/eta")
def get_order_eta(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    order = db.query(Order).filter(
        Order.id == order_id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    # Check authorization
    if current_user.role == UserRole.CUSTOMER:
        if order.customer_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="You cannot view this order"
            )

    elif current_user.role == UserRole.RESTAURANT:
        restaurant = db.query(Restaurant).filter(
            Restaurant.id == order.restaurant_id,
            Restaurant.owner_id == current_user.id
        ).first()

        if not restaurant:
            raise HTTPException(
                status_code=403,
                detail="You cannot view this order"
            )

    elif current_user.role == UserRole.RIDER:
        rider = db.query(Rider).filter(
            Rider.user_id == current_user.id,
            Rider.id == order.rider_id
        ).first()

        if not rider:
            raise HTTPException(
                status_code=403,
                detail="You cannot view this order"
            )

    elif current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=403,
            detail="Permission denied"
        )

    # Check whether a rider is assigned
    if order.rider_id is None:
        return {
            "order_id": order.id,
            "status": order.status.value,
            "eta_available": False,
            "message": "Waiting for rider assignment"
        }

    rider = db.query(Rider).filter(
        Rider.id == order.rider_id
    ).first()

    if not rider or rider.latitude is None or rider.longitude is None:
        return {
            "order_id": order.id,
            "status": order.status.value,
            "eta_available": False,
            "message": "Rider location is unavailable"
        }

    # Calculate straight-line distance
    distance = calculate_distance(
        rider.latitude,
        rider.longitude,
        order.delivery_latitude,
        order.delivery_longitude
    )

    # Estimate road distance
    road_distance = distance * 1.3

    # Average speed assumption: 20 km/h
    eta_minutes = round((road_distance / 20) * 60)

    return {
        "order_id": order.id,
        "status": order.status.value,
        "distance_km": round(road_distance, 2),
        "eta_minutes": eta_minutes,
        "average_speed_kmph": 20
    }