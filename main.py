from fastapi import FastAPI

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

from app.api.auth import router as auth_router

app.include_router(auth_router)
app.include_router(auth_router)

from app.api.eval import router as eval_router
app.include_router(eval_router)