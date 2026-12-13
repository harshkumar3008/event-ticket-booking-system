from datetime import datetime, timezone
from pydantic import BaseModel, Field, field_validator


def ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


class EventCreateRequest(BaseModel):
    event_code: str = Field(..., min_length=2, max_length=50)
    name: str = Field(..., min_length=2, max_length=150)
    venue: str = Field(..., min_length=2, max_length=150)
    category: str = Field(..., min_length=2, max_length=50)
    date_time: datetime
    ticket_price: float = Field(..., ge=0)
    seats_available: int = Field(..., ge=0)

    @field_validator("date_time")
    @classmethod
    def normalize_dt(cls, v: datetime) -> datetime:
        return ensure_utc(v)


class EventUpdateRequest(BaseModel):
    event_code: str | None = Field(default=None, min_length=2, max_length=50)
    name: str | None = Field(default=None, min_length=2, max_length=150)
    venue: str | None = Field(default=None, min_length=2, max_length=150)
    category: str | None = Field(default=None, min_length=2, max_length=50)
    date_time: datetime | None = None
    ticket_price: float | None = Field(default=None, ge=0)
    seats_available: int | None = Field(default=None, ge=0)

    @field_validator("date_time")
    @classmethod
    def normalize_dt(cls, v: datetime | None) -> datetime | None:
        return ensure_utc(v) if v is not None else None


class EventResponse(BaseModel):
    id: str
    event_code: str
    name: str
    venue: str
    category: str
    date_time: datetime
    ticket_price: float
    seats_available: int
