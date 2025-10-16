from pydantic import BaseModel
from datetime import datetime
from typing import List, Optional

class EventCreate(BaseModel):
    title: str
    description: str
    datetime: datetime
    location: str
    seats_available: int
    visibility: str  # PUBLIC / PRIVATE
    tags: Optional[List[str]] = []
    booking_limit: Optional[int] = None  # max seats per user

class EventUpdate(BaseModel):
    title: Optional[str]
    description: Optional[str]
    datetime: Optional[datetime]
    location: Optional[str]
    seats_available: Optional[int]
    visibility: Optional[str]
    tags: Optional[List[str]]
    booking_limit: Optional[int]

class BookingRequest(BaseModel):
    seats: int
