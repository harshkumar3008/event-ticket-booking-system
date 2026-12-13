
from datetime import datetime, timezone
from bson import ObjectId
from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo import ReturnDocument
from app.schemas.booking import BookingResponse
from app.schemas.event import EventResponse, ensure_utc
from app.services.event_service import EventService


class BookingService:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.events = db["events"]
        self.bookings = db["bookings"]

    @staticmethod
    def _serialize_booking(doc: dict) -> BookingResponse:
        booked_at = doc["booked_at"]
        if isinstance(booked_at, datetime) and booked_at.tzinfo is None:
            booked_at = booked_at.replace(tzinfo=timezone.utc)

        event_dt = doc.get("event_date_time")
        if isinstance(event_dt, datetime) and event_dt.tzinfo is None:
            event_dt = event_dt.replace(tzinfo=timezone.utc)

        return BookingResponse(
            id=str(doc["_id"]),
            user_id=doc["user_id"],
            event_id=doc["event_id"],
            event_name=doc.get("event_name"),
            event_code=doc.get("event_code"),
            event_date_time=event_dt,
            tickets=doc["tickets"],
            total_price=doc["total_price"],
            booked_at=booked_at,
            status=doc["status"],
        )

    async def book_tickets(self, event_id: str, user_id: str, tickets: int) -> BookingResponse:
        if not ObjectId.is_valid(event_id):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")

        oid = ObjectId(event_id)
        event = await self.events.find_one({"_id": oid})
        if not event:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")

        now = datetime.now(timezone.utc)
        event_dt = ensure_utc(event["date_time"])
        if event_dt <= now:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot book tickets for an event that has already started or passed.",
            )

        if tickets > event["seats_available"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Only {event['seats_available']} seats available.",
            )

        # Atomically decrement seats only if sufficient seats remain
        updated_event = await self.events.find_one_and_update(
            {"_id": oid, "seats_available": {"$gte": tickets}},
            {"$inc": {"seats_available": -tickets}},
            return_document=ReturnDocument.AFTER,
        )
        if not updated_event:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Insufficient seats available.",
            )

        total_price = round(float(event["ticket_price"]) * tickets, 2)
        booking_doc = {
            "user_id": user_id,
            "event_id": event_id,
            "event_name": event["name"],
            "event_code": event["event_code"],
            "event_date_time": event_dt,
            "tickets": tickets,
            "total_price": total_price,
            "booked_at": now,
            "status": "confirmed",
        }
        result = await self.bookings.insert_one(booking_doc)
        booking_doc["_id"] = result.inserted_id
        return self._serialize_booking(booking_doc)

    async def add_seats(self, event_id: str, seats: int) -> EventResponse:
        if not ObjectId.is_valid(event_id):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")

        updated_event = await self.events.find_one_and_update(
            {"_id": ObjectId(event_id)},
            {"$inc": {"seats_available": seats}},
            return_document=ReturnDocument.AFTER,
        )
        if not updated_event:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")

        return EventService._serialize(updated_event)

    async def get_user_bookings(self, user_id: str) -> list[BookingResponse]:
        cursor = self.bookings.find({"user_id": user_id}).sort("booked_at", -1)
        docs = await cursor.to_list(length=500)
        return [self._serialize_booking(doc) for doc in docs]

    async def cancel_booking(self, booking_id: str, user_id: str) -> BookingResponse:
        if not ObjectId.is_valid(booking_id):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found.")

        oid = ObjectId(booking_id)
        booking = await self.bookings.find_one({"_id": oid})
        if not booking:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found.")

        if booking["user_id"] != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to cancel this booking.",
            )

        if booking["status"] == "cancelled":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This booking has already been cancelled.",
            )

        event = await self.events.find_one({"_id": ObjectId(booking["event_id"])})
        now = datetime.now(timezone.utc)
        event_dt = ensure_utc(event["date_time"]) if event else ensure_utc(booking["event_date_time"])
        if event_dt <= now:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot cancel a booking after the event has already started.",
            )

        updated_booking = await self.bookings.find_one_and_update(
            {"_id": oid, "status": "confirmed"},
            {"$set": {"status": "cancelled"}},
            return_document=ReturnDocument.AFTER,
        )
        if not updated_booking:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This booking has already been cancelled.",
            )

        if event:
            await self.events.update_one(
                {"_id": ObjectId(booking["event_id"])},
                {"$inc": {"seats_available": booking["tickets"]}},
            )

        return self._serialize_booking(updated_booking)
