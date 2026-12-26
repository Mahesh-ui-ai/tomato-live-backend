from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.order import Order
from app.models.user import User, UserRole
from app.core.dependencies import get_current_user

router = APIRouter(
    prefix="/api/support",
    tags=["AI Customer Support"]
)


class SupportRequest(BaseModel):
    order_id: int
    question: str


@router.post("/ask")
def ask_support(
    request: SupportRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    order = db.query(Order).filter(
        Order.id == request.order_id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    if (
        current_user.role == UserRole.CUSTOMER
        and order.customer_id != current_user.id
    ):
        raise HTTPException(
            status_code=403,
            detail="You cannot access this order"
        )

    if current_user.role not in [
        UserRole.CUSTOMER,
        UserRole.ADMIN
    ]:
        raise HTTPException(
            status_code=403,
            detail="Access denied"
        )

    status_value = order.status.value

    if status_value == "DELIVERED":
        explanation = "Your order has been delivered."

    elif status_value == "CANCELLED":
        explanation = "Your order has been cancelled."

    elif order.rider_id is None:
        explanation = (
            "Your order has not yet been assigned to a rider."
        )

    else:
        explanation = (
            "Your order has a rider assigned. "
            "Check the live tracking endpoint for updates."
        )

    return {
        "order_id": order.id,
        "order_status": status_value,
        "answer": explanation,
        "source": "live_database"
    }