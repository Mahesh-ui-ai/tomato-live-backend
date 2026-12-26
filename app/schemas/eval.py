from pydantic import BaseModel, Field


class Location(BaseModel):
    lat: float
    lng: float


class EvalActorsRequest(BaseModel):
    riders: int = Field(ge=0, le=50)
    restaurants: int = Field(ge=0, le=20)
    customers: int = Field(ge=0, le=100)

    near: Location

    rider_capacity: int = Field(default=2, ge=1, le=10)