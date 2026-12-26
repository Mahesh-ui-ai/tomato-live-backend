
from celery import Celery
from app.core.config import settings


celery_app = Celery(
    "tomato_live",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=["app.workers.dispatch_workers"],
)


celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    result_expires=3600,
)


celery_app.conf.beat_schedule = {
    "dispatch-ready-orders-every-5-seconds": {
        "task": "app.workers.dispatch_workers.dispatch_ready_orders",
        "schedule": 5.0,
    },
}
