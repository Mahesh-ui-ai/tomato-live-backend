
from app.workers.celery_app import celery_app
from app.db.database import SessionLocal
from app.models.order import Order, OrderStatus
from app.services.dispatch_services import dispatch_order


@celery_app.task
def dispatch_ready_orders():

    db = SessionLocal()

    try:
        # Fetch all READY orders that have no assigned rider
        ready_orders = (
            db.query(Order.id)
            .filter(
                Order.status == OrderStatus.READY,
                Order.rider_id.is_(None)
            )
            .all()
        )

        for (order_id,) in ready_orders:

            try:
                # Dispatch order to nearest eligible rider
                offer = dispatch_order(db, order_id)

                # Commit the transaction
                db.commit()

                if offer:
                    print(
                        f"Offer {offer.id} created for "
                        f"order {order_id}, rider {offer.rider_id}"
                    )
                else:
                    print(
                        f"No eligible rider found for order {order_id}"
                    )

            except Exception as error:

                # Rollback only the failed order transaction
                db.rollback()

                print(
                    f"Dispatch failed for order {order_id}: {error}"
                )

    finally:
        # Always close database session
        db.close()
