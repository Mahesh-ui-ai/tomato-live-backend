from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from app.models.order import Order, OrderStatus
from app.models.rider_offer import RiderOffer, OfferStatus
from datetime import datetime, timezone

from app.db.database import get_db
from app.models.user import User, UserRole
from app.models.rider import Rider
from app.schemas.rider import RiderLocationUpdate
from app.core.dependencies import get_current_user

router = APIRouter(
    prefix="/api/riders",
    tags=["Riders"]
)

@router.post("/{rider_id}/location")
def update_rider_location(
    rider_id: int,
    location_data: RiderLocationUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Only riders can update their location
    if current_user.role != UserRole.RIDER:
        raise HTTPException(
            status_code=403,
            detail="Only riders can update their location"
        )

    # Find the rider linked to the logged-in user
    rider = db.query(Rider).filter(
        Rider.id == rider_id,
        Rider.user_id == current_user.id
    ).first()

    if not rider:
        raise HTTPException(
            status_code=404,
            detail="Rider not found"
        )

    # Update location
    rider.latitude = location_data.latitude
    rider.longitude = location_data.longitude
    rider.last_location_at = datetime.now(timezone.utc)
    rider.is_available = True

    db.commit()
    db.refresh(rider)

    return {
        "message": "Location updated successfully",
        "rider_id": rider.id,
        "latitude": rider.latitude,
        "longitude": rider.longitude,
        "last_location_at": rider.last_location_at
    }
from app.services.rider_service import is_rider_online

@router.get("/{rider_id}/availability")
def get_rider_availability(
    rider_id: int,
    db: Session = Depends(get_db)
):
    rider = db.query(Rider).filter(
        Rider.id == rider_id
    ).first()

    if not rider:
        raise HTTPException(
            status_code=404,
            detail="Rider not found"
        )

    online = is_rider_online(rider.last_location_at)

    return {
        "rider_id": rider.id,
        "online": online,
        "last_location_at": rider.last_location_at
    }

@router.get("/{rider_id}/offers")
def get_rider_offers(
    rider_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Only riders can view their offers
    if current_user.role != UserRole.RIDER:
        raise HTTPException(
            status_code=403,
            detail="Only riders can view offers"
        )

    # Verify rider ownership
    rider = db.query(Rider).filter(
        Rider.id == rider_id,
        Rider.user_id == current_user.id
    ).first()

    if not rider:
        raise HTTPException(
            status_code=404,
            detail="Rider not found"
        )

    now = datetime.now(timezone.utc)

    # Get pending, non-expired offers
    offers = db.query(RiderOffer).filter(
        RiderOffer.rider_id == rider_id,
        RiderOffer.status == OfferStatus.PENDING,
        RiderOffer.expires_at > now
    ).all()

    return {
        "offers": [
            {
                "offer_id": offer.id,
                "order_id": offer.order_id
            }
            for offer in offers
        ]
    }


@router.post("/{rider_id}/offers/{offer_id}/accept")
def accept_rider_offer(
    rider_id: int,
    offer_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Only riders can accept offers
    if current_user.role != UserRole.RIDER:
        raise HTTPException(
            status_code=403,
            detail="Only riders can accept offers"
        )

    # Lock and verify the rider
    rider = db.query(Rider).filter(
        Rider.id == rider_id,
        Rider.user_id == current_user.id
    ).with_for_update().first()

    if not rider:
        raise HTTPException(
            status_code=404,
            detail="Rider not found"
        )

    # Lock and find the offer
    offer = db.query(RiderOffer).filter(
        RiderOffer.id == offer_id,
        RiderOffer.rider_id == rider_id
    ).with_for_update().first()

    if not offer:
        raise HTTPException(
            status_code=404,
            detail="Offer not found"
        )

    now = datetime.now(timezone.utc)

    expires_at = offer.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if offer.status != OfferStatus.PENDING:
        raise HTTPException(
            status_code=400,
            detail="Offer is no longer pending"
        )

    if expires_at <= now:
        offer.status = OfferStatus.EXPIRED
        db.commit()

        raise HTTPException(
            status_code=400,
            detail="Offer has expired"
        )

    # Lock the order to prevent another rider
    # from accepting the same order
    order = db.query(Order).filter(
        Order.id == offer.order_id
    ).with_for_update().first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    if order.status != OrderStatus.READY:
        raise HTTPException(
            status_code=400,
            detail="Order is not ready for pickup"
        )

    if order.rider_id is not None:
        raise HTTPException(
            status_code=409,
            detail="Order has already been assigned"
        )

    # Check rider capacity
    if rider.active_order_count >= rider.capacity:
        raise HTTPException(
            status_code=400,
            detail="Rider capacity is full"
        )

    # Assign the order
    order.rider_id = rider.id

    # Update rider's active order count
    rider.active_order_count += 1

    if rider.active_order_count >= rider.capacity:
        rider.is_available = False

    # Accept this offer
    offer.status = OfferStatus.ACCEPTED

    # Expire other pending offers for this order
    db.query(RiderOffer).filter(
        RiderOffer.order_id == order.id,
        RiderOffer.id != offer.id,
        RiderOffer.status == OfferStatus.PENDING
    ).update(
        {"status": OfferStatus.EXPIRED},
        synchronize_session=False
    )

    db.commit()

    db.refresh(order)
    db.refresh(rider)
    db.refresh(offer)

    return {
        "message": "Offer accepted successfully",
        "offer_id": offer.id,
        "order_id": order.id,
        "rider_id": rider.id,
        "order_status": order.status,
        "active_order_count": rider.active_order_count
    }

