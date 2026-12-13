
from datetime import datetime, timezone
import re
from bson import ObjectId
from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from app.schemas.event import EventCreateRequest, EventUpdateRequest, EventResponse, ensure_utc


class EventService:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.events = db["events"]

    @staticmethod
    def _serialize(doc: dict) -> EventResponse:
        dt = doc["date_time"]
        if isinstance(dt, datetime) and dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return EventResponse(
            id=str(doc["_id"]),
            event_code=doc["event_code"],
            name=doc["name"],
            venue=doc["venue"],
            category=doc["category"],
            date_time=dt,
            ticket_price=doc["ticket_price"],
            seats_available=doc["seats_available"],
        )

    async def create_event(self, payload: EventCreateRequest) -> EventResponse:
        normalized_code = payload.event_code.strip().upper()
        existing = await self.events.find_one({"event_code": normalized_code})
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Event code '{normalized_code}' already exists.",
            )

        doc = {
            "event_code": normalized_code,
            "name": payload.name.strip(),
            "venue": payload.venue.strip(),
            "category": payload.category.strip().lower(),
            "date_time": ensure_utc(payload.date_time),
            "ticket_price": float(payload.ticket_price),
            "seats_available": int(payload.seats_available),
        }
        result = await self.events.insert_one(doc)
        doc["_id"] = result.inserted_id
        return self._serialize(doc)

    async def list_upcoming_events(self) -> list[EventResponse]:
        now = datetime.now(timezone.utc)
        cursor = self.events.find({"date_time": {"$gt": now}}).sort("date_time", 1)
        docs = await cursor.to_list(length=500)
        return [self._serialize(doc) for doc in docs]

    async def search_events(
        self,
        name: str | None = None,
        venue: str | None = None,
        category: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        min_price: float | None = None,
        max_price: float | None = None,
    ) -> list[EventResponse]:
        query: dict = {}

        if name:
            query["name"] = {"$regex": re.escape(name.strip()), "$options": "i"}
        if venue:
            query["venue"] = {"$regex": re.escape(venue.strip()), "$options": "i"}
        if category:
            query["category"] = category.strip().lower()

        if start_date is not None or end_date is not None:
            date_filter: dict = {}
            if start_date is not None:
                date_filter["$gte"] = ensure_utc(start_date)
            if end_date is not None:
                date_filter["$lte"] = ensure_utc(end_date)
            query["date_time"] = date_filter

        if min_price is not None or max_price is not None:
            price_filter: dict = {}
            if min_price is not None:
                price_filter["$gte"] = min_price
            if max_price is not None:
                price_filter["$lte"] = max_price
            query["ticket_price"] = price_filter

        cursor = self.events.find(query).sort("date_time", 1)
        docs = await cursor.to_list(length=500)
        return [self._serialize(doc) for doc in docs]

    async def update_event(self, event_id: str, payload: EventUpdateRequest) -> EventResponse:
        if not ObjectId.is_valid(event_id):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")

        oid = ObjectId(event_id)
        existing_event = await self.events.find_one({"_id": oid})
        if not existing_event:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")

        updates = payload.model_dump(exclude_unset=True)
        if "event_code" in updates and updates["event_code"] is not None:
            normalized_code = updates["event_code"].strip().upper()
            conflict = await self.events.find_one(
                {"event_code": normalized_code, "_id": {"$ne": oid}}
            )
            if conflict:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Event code '{normalized_code}' already exists.",
                )
            updates["event_code"] = normalized_code

        if "category" in updates and updates["category"] is not None:
            updates["category"] = updates["category"].strip().lower()

        if updates:
            await self.events.update_one({"_id": oid}, {"$set": updates})

        updated_doc = await self.events.find_one({"_id": oid})
        return self._serialize(updated_doc)

    async def delete_event(self, event_id: str) -> None:
        if not ObjectId.is_valid(event_id):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")

        result = await self.events.delete_one({"_id": ObjectId(event_id)})
        if result.deleted_count == 0:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")
