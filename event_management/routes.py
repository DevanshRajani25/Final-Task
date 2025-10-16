from fastapi import APIRouter, HTTPException, Depends
from auth_helper import get_current_user
from .database import events_collection, bookings_collection
from .models import EventCreate, EventUpdate, BookingRequest
from datetime import datetime
from bson import ObjectId

event_router = APIRouter(prefix="/events", tags=["Event Management"])

# Create Event
@event_router.post("/")
def create_event(event: EventCreate, current_user: dict = Depends(get_current_user)):
    event_dict = event.dict()
    event_dict.update({
        "creator": current_user["username"],
        "created_at": datetime.utcnow(),
        "bookings_count": 0,
        "is_deleted": False
    })
    res = events_collection.insert_one(event_dict)
    return {"message": "Event created", "event_id": str(res.inserted_id)}

# Update Event
@event_router.put("/{event_id}")
def update_event(event_id: str, event: EventUpdate, current_user: dict = Depends(get_current_user)):
    db_event = events_collection.find_one({"_id": ObjectId(event_id), "is_deleted": False})
    if not db_event:
        raise HTTPException(status_code=404, detail="Event not found")
    if db_event["creator"] != current_user["username"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    events_collection.update_one({"_id": ObjectId(event_id)}, {"$set": event.dict(exclude_unset=True)})
    return {"message": "Event updated"}

# Soft delete event
@event_router.delete("/{event_id}")
def delete_event(event_id: str, current_user: dict = Depends(get_current_user)):
    db_event = events_collection.find_one({"_id": ObjectId(event_id)})
    if not db_event:
        raise HTTPException(status_code=404, detail="Event not found")
    if db_event["creator"] != current_user["username"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    events_collection.update_one({"_id": ObjectId(event_id)}, {"$set": {"is_deleted": True}})
    return {"message": "Event soft deleted"}

# Browse public events with filtering
@event_router.get("/")
def browse_events(search: str = "", upcoming: bool = True, seats_available: bool = True):
    query = {"visibility": "PUBLIC", "is_deleted": False}
    if search:
        query["$or"] = [
            {"title": {"$regex": search, "$options": "i"}},
            {"location": {"$regex": search, "$options": "i"}}
        ]
    if upcoming:
        query["datetime"] = {"$gte": datetime.utcnow()}
    if seats_available:
        query["seats_available"] = {"$gt": 0}
    events = list(events_collection.find(query))
    for e in events:
        e["_id"] = str(e["_id"])
    return events

# Book seats
@event_router.post("/{event_id}/book")
def book_event(event_id: str, booking: BookingRequest, current_user: dict = Depends(get_current_user)):
    event = events_collection.find_one({"_id": ObjectId(event_id), "is_deleted": False})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    if booking.seats > event["seats_available"]:
        raise HTTPException(status_code=400, detail="Not enough seats available")

    # Check user booking limit
    user_bookings = bookings_collection.aggregate([
        {"$match": {"event_id": event_id, "user": current_user["username"]}},
        {"$group": {"_id": "$user", "total": {"$sum": "$seats"}}}
    ])
    booked = 0
    for u in user_bookings:
        booked = u["total"]
    if event.get("booking_limit") and (booked + booking.seats) > event["booking_limit"]:
        raise HTTPException(status_code=400, detail="Booking limit exceeded")

    # Create booking
    bookings_collection.insert_one({
        "event_id": event_id,
        "user": current_user["username"],
        "seats": booking.seats,
        "booked_at": datetime.utcnow()
    })

    # Update seats
    events_collection.update_one(
        {"_id": ObjectId(event_id)},
        {"$inc": {"seats_available": -booking.seats, "bookings_count": booking.seats}}
    )

    # Mock email
    print(f"Email sent to {current_user['username']} for booking {booking.seats} seats for {event['title']}")

    return {"message": "Booking successful"}

# User dashboard: events created
@event_router.get("/dashboard/my_events")
def my_events(current_user: dict = Depends(get_current_user)):
    events = list(events_collection.find({"creator": current_user["username"], "is_deleted": False}))
    for e in events:
        e["_id"] = str(e["_id"])
    return events

# User dashboard: bookings
@event_router.get("/dashboard/my_bookings")
def my_bookings(current_user: dict = Depends(get_current_user)):
    bookings = list(bookings_collection.find({"user": current_user["username"]}))
    for b in bookings:
        b["_id"] = str(b["_id"])
    return bookings
