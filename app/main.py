from fastapi import FastAPI

from app.api.auth import router as auth_router
from app.api.orders import router as orders_router
from app.api.riders import router as riders_router
from app.api.payments import router as payments_router
from app.api.eval import router as eval_router
from app.api.support import router as support_router


app = FastAPI(
    title="Tomato Live API",
    description="Food Order Dispatch and Live Tracking Backend",
    version="1.0.0"
)


@app.get("/")
def home():
    return {
        "message": "Welcome to Tomato Live Backend",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "Tomato Live"
    }


# Register all routers
app.include_router(auth_router)
app.include_router(orders_router)
app.include_router(riders_router)
app.include_router(payments_router)
app.include_router(support_router)
app.include_router(eval_router)