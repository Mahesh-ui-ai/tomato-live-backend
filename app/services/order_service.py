from fastapi import HTTPException
from app.models.order import OrderStatus
from app.models.user import UserRole


ALLOWED_TRANSITIONS = {
    OrderStatus.PLACED: [
        OrderStatus.ACCEPTED,
        OrderStatus.CANCELLED
    ],
    OrderStatus.ACCEPTED: [
        OrderStatus.READY,
        OrderStatus.CANCELLED
    ],
    OrderStatus.READY: [
        OrderStatus.PICKED_UP
    ],
    OrderStatus.PICKED_UP: [
        OrderStatus.DELIVERED
    ],
    OrderStatus.DELIVERED: [],
    OrderStatus.CANCELLED: []
}


def validate_status_transition(current_status, new_status):
    allowed = ALLOWED_TRANSITIONS[current_status]

    if new_status not in allowed:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid transition: {current_status} to {new_status}"
        )

    return True


def can_update_order_status(role, current_status, new_status):

    permissions = {
        UserRole.RESTAURANT: [
            (OrderStatus.ACCEPTED, OrderStatus.READY)
        ],
        UserRole.RIDER: [
            (OrderStatus.READY, OrderStatus.PICKED_UP),
            (OrderStatus.PICKED_UP, OrderStatus.DELIVERED)
        ],
        UserRole.CUSTOMER: [
            (OrderStatus.PLACED, OrderStatus.CANCELLED)
        ]
    }

    if role == UserRole.ADMIN:
        return True

    allowed = permissions.get(role, [])

    return (current_status, new_status) in allowed