
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field, StrictInt


class BookTicketsRequest(BaseModel):
    tickets: StrictInt = Field(..., ge=1)


class AddSeatsRequest(BaseModel):
    seats: StrictInt = Field(..., ge=1)


class BookingResponse(BaseModel):
    id: str
    user_id: str
    event_id: str
    event_name: str | None = None
    event_code: str | None = None
    event_date_time: datetime | None = None
    tickets: int
    total_price: float
    booked_at: datetime
    status: Literal["confirmed", "cancelled"]
