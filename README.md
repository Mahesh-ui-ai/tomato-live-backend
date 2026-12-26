# Tomato Live - Food Order Dispatch & Tracking Backend

A food delivery backend built with FastAPI, PostgreSQL, Redis and Celery.

## Features
- JWT authentication
- Order management
- Distance-based rider assignment
- Automated dispatch with Celery
- Rider location updates and delivery tracking
- ETA calculation and payment webhook

## Tech Stack
Python, FastAPI, PostgreSQL, SQLAlchemy, Redis, Celery and Pytest.

## Run Locally
```powershell
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

API documentation: http://127.0.0.1:8000/docs

## GitHub
https://github.com/Mahesh-ui-ai/tomato-live-backend
