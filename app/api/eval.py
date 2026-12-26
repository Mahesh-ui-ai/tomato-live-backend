from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import uuid

from app.db.database import get_db
from app.core.config import settings
from app.core.security import hash_password, create_access_token

from app.models.user import User, UserRole
from app.models.restaurant import Restaurant
from app.models.rider import Rider

from app.schemas.eval import EvalActorsRequest

router = APIRouter(
    prefix="/api/eval",
    tags=["Evaluation"]
)


@router.post("/actors")
def create_eval_actors(
    request: EvalActorsRequest,
    db: Session = Depends(get_db)
):

    if not settings.EVAL_MODE:
        raise HTTPException(
            status_code=403,
            detail="Evaluation mode is disabled"
        )

    actors = {
        "customers": [],
        "restaurants": [],
        "riders": []
    }

    try:

        # Create customers
        for i in range(request.customers):

            email = f"eval_customer_{uuid.uuid4().hex[:8]}_{i+1}@tomatolive.test"
            password = "EvalCustomer@123"

            user = User(
                full_name=f"Evaluation Customer {i+1}",
                email=email,
                hashed_password=hash_password(password),
                role=UserRole.CUSTOMER
            )

            db.add(user)
            db.flush()

            token = create_access_token(
                user_id=user.id,
                role=user.role.value
            )

            actors["customers"].append({
                "id": user.id,
                "email": email,
                "password": password,
                "token": token
            })

        # Create restaurants
        for i in range(request.restaurants):

            email = f"eval_customer_{uuid.uuid4().hex[:8]}_{i+1}@tomatolive.test"
            password = "EvalRestaurant@123"

            user = User(
                full_name=f"Evaluation Restaurant Owner {i+1}",
                email=email,
                hashed_password=hash_password(password),
                role=UserRole.RESTAURANT
            )

            db.add(user)
            db.flush()

            restaurant = Restaurant(
                owner_id=user.id,
                name=f"Evaluation Restaurant {i+1}",
                address="Evaluation Test Location",
                latitude=request.near.lat,
                longitude=request.near.lng,
                is_active=True
            )

            db.add(restaurant)
            db.flush()

            token = create_access_token(
                user_id=user.id,
                role=user.role.value
            )

            actors["restaurants"].append({
                "id": restaurant.id,
                "user_id": user.id,
                "email": email,
                "password": password,
                "token": token
            })

        # Create riders
        for i in range(request.riders):

            email = f"eval_customer_{uuid.uuid4().hex[:8]}_{i+1}@tomatolive.test"
            password = "EvalRider@123"

            user = User(
                full_name=f"Evaluation Rider {i+1}",
                email=email,
                hashed_password=hash_password(password),
                role=UserRole.RIDER
            )

            db.add(user)
            db.flush()

            rider = Rider(
                user_id=user.id,
                latitude=request.near.lat,
                longitude=request.near.lng,
                is_available=True,
                active_order_count=0,
                capacity=request.rider_capacity
            )

            db.add(rider)
            db.flush()

            token = create_access_token(
                user_id=user.id,
                role=user.role.value
            )

            actors["riders"].append({
                "id": rider.id,
                "user_id": user.id,
                "email": email,
                "password": password,
                "token": token
            })

        db.commit()

        return {
            "message": "Evaluation actors created successfully",
            "actors": actors
        }

    except Exception:
        db.rollback()
        raise