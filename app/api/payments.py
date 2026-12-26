import json
import hmac
import hashlib
import time

from decimal import Decimal

from fastapi import (
    APIRouter,
    Request,
    Header,
    HTTPException,
    Depends
)

from sqlalchemy.orm import Session

from app.db.database import get_db
from app.core.config import settings
from app.models.order import Order
from app.models.payment import Payment, PaymentStatus


def verify_webhook_signature(
    payload: bytes,
    signature_header: str
):
    try:
        parts = dict(
            item.split("=", 1)
            for item in signature_header.split(",")
        )

        timestamp = parts["t"]
        received_signature = parts["v1"]

        timestamp_int = int(timestamp)

    except (ValueError, KeyError):
        raise HTTPException(
            status_code=400,
            detail="Invalid signature format"
        )

    # Reject old webhook requests
    if abs(time.time() - timestamp_int) > 300:
        raise HTTPException(
            status_code=400,
            detail="Webhook timestamp expired"
        )

    signed_payload = (
        timestamp.encode() + b"." + payload
    )

    expected_signature = hmac.new(
        settings.PAYMENT_WEBHOOK_SECRET.encode(),
        signed_payload,
        hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(
        expected_signature,
        received_signature
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid webhook signature"
        )

router = APIRouter(
    prefix="/api/payments",
    tags=["Payments"]
)

@router.post("/webhook")
async def payment_webhook(
    request: Request,
    x_signature: str = Header(...),
    db: Session = Depends(get_db)
):
    payload = await request.body()

    # Verify webhook signature
    verify_webhook_signature(payload, x_signature)

    try:
        event = json.loads(payload)
    except json.JSONDecodeError:
        raise HTTPException(
            status_code=400,
            detail="Invalid JSON payload"
        )

    if event.get("type") != "payment.succeeded":
        return {"message": "Event ignored"}

    data = event.get("data", {})

    gateway_payment_id = data.get("id")
    order_id = data.get("order_id")
    amount = data.get("amount")

    if not gateway_payment_id or order_id is None or amount is None:
        raise HTTPException(
            status_code=400,
            detail="Missing payment details"
        )

    try:
        amount = Decimal(str(amount))
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Invalid payment amount"
        )

    if not amount.is_finite() or amount <= 0:
        raise HTTPException(
            status_code=400,
            detail="Invalid payment amount"
        )

    order = db.query(Order).filter(
        Order.id == order_id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    if amount != Decimal(str(order.total)):
        raise HTTPException(
            status_code=400,
            detail="Payment amount mismatch"
        )

    # Check whether this gateway payment was already processed
    existing_payment = db.query(Payment).filter(
        Payment.gateway_payment_id == gateway_payment_id
    ).first()

    if existing_payment:
        return {"message": "Payment already processed"}

    # Check whether this order already has a payment
    existing_order_payment = db.query(Payment).filter(
        Payment.order_id == order_id
    ).first()

    if existing_order_payment:
        raise HTTPException(
            status_code=409,
            detail="Payment already exists for this order"
        )

    payment = Payment(
        order_id=order_id,
        gateway_payment_id=gateway_payment_id,
        amount=amount,
        status=PaymentStatus.SUCCEEDED
    )

    db.add(payment)

    try:
        db.commit()
        db.refresh(payment)
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Payment could not be processed"
        )

    return {
        "message": "Payment successful",
        "payment_id": payment.id,
        "order_id": payment.order_id,
        "status": payment.status.value
    }