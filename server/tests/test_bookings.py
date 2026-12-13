from datetime import datetime, timedelta, timezone
import pytest
from bson import ObjectId


def future_iso(days: int = 7) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()


def past_iso(days: int = 2) -> str:
    return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()


async def create_sample_event(client, admin_headers, **overrides) -> dict:
    payload = {
        "event_code": "EVT-BOOK-01",
        "name": "Championship Finals",
        "venue": "Metro Stadium",
        "category": "sports",
        "date_time": future_iso(5),
        "ticket_price": 50.0,
        "seats_available": 10,
        **overrides,
    }
    res = await client.post("/api/events", json=payload, headers=admin_headers)
    assert res.status_code == 201
    return res.json()


@pytest.mark.asyncio
async def test_book_tickets_success_decrements_seats_and_calculates_total(
    client, admin_headers, user_headers
):
    event = await create_sample_event(client, admin_headers, ticket_price=45.0, seats_available=20)
    event_id = event["id"]

    res = await client.post(
        f"/api/events/{event_id}/book",
        json={"tickets": 3},
        headers=user_headers,
    )
    assert res.status_code == 201
    booking = res.json()
    assert booking["event_id"] == event_id
    assert booking["tickets"] == 3
    assert booking["total_price"] == 135.0
    assert booking["status"] == "confirmed"
    assert "booked_at" in booking

    # Verify seats_available decreased from 20 to 17
    events_res = await client.get("/api/events", headers=user_headers)
    updated_event = next(e for e in events_res.json() if e["id"] == event_id)
    assert updated_event["seats_available"] == 17


@pytest.mark.asyncio
async def test_book_invalid_ticket_counts_rejected_without_changing_seats(
    client, admin_headers, user_headers
):
    event = await create_sample_event(client, admin_headers, seats_available=5)
    event_id = event["id"]

    for bad_payload in [{"tickets": 0}, {"tickets": -2}, {"tickets": 2.5}, {"tickets": 6}]:
        res = await client.post(
            f"/api/events/{event_id}/book",
            json=bad_payload,
            headers=user_headers,
        )
        assert res.status_code in (400, 422)

    events_res = await client.get("/api/events", headers=user_headers)
    unchanged = next(e for e in events_res.json() if e["id"] == event_id)
    assert unchanged["seats_available"] == 5


@pytest.mark.asyncio
async def test_book_past_event_rejected(client, admin_headers, user_headers):
    past_event = await create_sample_event(
        client,
        admin_headers,
        event_code="EVT-PAST-BOOK",
        date_time=past_iso(1),
        seats_available=10,
    )
    res = await client.post(
        f"/api/events/{past_event['id']}/book",
        json={"tickets": 1},
        headers=user_headers,
    )
    assert res.status_code == 400
    assert "past" in res.json()["detail"].lower() or "started" in res.json()["detail"].lower()


@pytest.mark.asyncio
async def test_add_seats_admin_only(client, admin_headers, user_headers):
    event = await create_sample_event(client, admin_headers, seats_available=10)
    event_id = event["id"]

    forbidden = await client.post(
        f"/api/events/{event_id}/add-seats",
        json={"seats": 25},
        headers=user_headers,
    )
    assert forbidden.status_code == 403

    ok = await client.post(
        f"/api/events/{event_id}/add-seats",
        json={"seats": 25},
        headers=admin_headers,
    )
    assert ok.status_code == 200
    assert ok.json()["seats_available"] == 35


@pytest.mark.asyncio
async def test_get_my_bookings_returns_only_current_user_bookings(
    client, admin_headers, user_headers
):
    event = await create_sample_event(client, admin_headers, seats_available=30)
    event_id = event["id"]

    # Regular user books 2 tickets
    await client.post(f"/api/events/{event_id}/book", json={"tickets": 2}, headers=user_headers)
    # Admin user books 4 tickets
    await client.post(f"/api/events/{event_id}/book", json={"tickets": 4}, headers=admin_headers)

    my_res = await client.get("/api/bookings/me", headers=user_headers)
    assert my_res.status_code == 200
    bookings = my_res.json()
    assert len(bookings) == 1
    assert bookings[0]["tickets"] == 2


@pytest.mark.asyncio
async def test_cancel_booking_restores_seats_and_enforces_rules(
    client, admin_headers, user_headers
):
    event = await create_sample_event(client, admin_headers, seats_available=12)
    event_id = event["id"]

    book_res = await client.post(
        f"/api/events/{event_id}/book",
        json={"tickets": 4},
        headers=user_headers,
    )
    booking_id = book_res.json()["id"]

    # Another user (admin) cannot cancel someone else's booking
    other_cancel = await client.post(
        f"/api/bookings/{booking_id}/cancel",
        headers=admin_headers,
    )
    assert other_cancel.status_code == 403

    # Owner cancels booking -> seats return from 8 back to 12
    cancel_res = await client.post(
        f"/api/bookings/{booking_id}/cancel",
        headers=user_headers,
    )
    assert cancel_res.status_code == 200
    assert cancel_res.json()["status"] == "cancelled"

    events_res = await client.get("/api/events", headers=user_headers)
    restored = next(e for e in events_res.json() if e["id"] == event_id)
    assert restored["seats_available"] == 12

    # Cannot cancel the same booking twice
    second_cancel = await client.post(
        f"/api/bookings/{booking_id}/cancel",
        headers=user_headers,
    )
    assert second_cancel.status_code == 400


@pytest.mark.asyncio
async def test_cancel_booking_after_event_started_rejected(
    client, admin_headers, user_headers, setup_test_db
):
    event = await create_sample_event(client, admin_headers, seats_available=10)
    event_id = event["id"]

    book_res = await client.post(
        f"/api/events/{event_id}/book",
        json={"tickets": 2},
        headers=user_headers,
    )
    booking_id = book_res.json()["id"]

    # Simulate time passing by moving event date_time into the past in DB
    await setup_test_db["events"].update_one(
        {"_id": ObjectId(event_id)},
        {"$set": {"date_time": datetime.now(timezone.utc) - timedelta(hours=1)}},
    )

    late_cancel = await client.post(
        f"/api/bookings/{booking_id}/cancel",
        headers=user_headers,
    )
    assert late_cancel.status_code == 400
    assert "started" in late_cancel.json()["detail"].lower()
