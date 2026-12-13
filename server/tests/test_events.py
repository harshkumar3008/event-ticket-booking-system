from datetime import datetime, timedelta, timezone
import pytest


def future_iso(days: int = 7) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()


def past_iso(days: int = 2) -> str:
    return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()


@pytest.mark.asyncio
async def test_create_event_admin_success(client, admin_headers):
    payload = {
        "event_code": "EVT-CONCERT-01",
        "name": "Symphony Under The Stars",
        "venue": "Grand Arena",
        "category": "concert",
        "date_time": future_iso(10),
        "ticket_price": 75.0,
        "seats_available": 150,
    }
    res = await client.post("/api/events", json=payload, headers=admin_headers)
    assert res.status_code == 201
    data = res.json()
    assert data["event_code"] == "EVT-CONCERT-01"
    assert data["name"] == "Symphony Under The Stars"
    assert data["seats_available"] == 150
    assert "id" in data


@pytest.mark.asyncio
async def test_create_event_non_admin_forbidden(client, user_headers):
    payload = {
        "event_code": "EVT-USER-01",
        "name": "Unauthorized Event",
        "venue": "Local Hall",
        "category": "conference",
        "date_time": future_iso(5),
        "ticket_price": 20.0,
        "seats_available": 50,
    }
    res = await client.post("/api/events", json=payload, headers=user_headers)
    assert res.status_code == 403


@pytest.mark.asyncio
async def test_create_event_duplicate_code_rejected(client, admin_headers):
    payload = {
        "event_code": "EVT-DUP-01",
        "name": "Tech Summit 2026",
        "venue": "Convention Center",
        "category": "conference",
        "date_time": future_iso(14),
        "ticket_price": 120.0,
        "seats_available": 300,
    }
    first = await client.post("/api/events", json=payload, headers=admin_headers)
    assert first.status_code == 201

    second = await client.post("/api/events", json={**payload, "name": "Different Name"}, headers=admin_headers)
    assert second.status_code == 400
    assert "event code" in second.json()["detail"].lower()


@pytest.mark.asyncio
async def test_list_upcoming_events_excludes_past(client, admin_headers, user_headers):
    await client.post("/api/events", json={
        "event_code": "EVT-PAST-01",
        "name": "Old Show",
        "venue": "City Theatre",
        "category": "theatre",
        "date_time": past_iso(3),
        "ticket_price": 40.0,
        "seats_available": 80,
    }, headers=admin_headers)

    await client.post("/api/events", json={
        "event_code": "EVT-FUTURE-01",
        "name": "Upcoming Championship",
        "venue": "National Stadium",
        "category": "sports",
        "date_time": future_iso(5),
        "ticket_price": 90.0,
        "seats_available": 500,
    }, headers=admin_headers)

    res = await client.get("/api/events", headers=user_headers)
    assert res.status_code == 200
    events = res.json()
    assert len(events) == 1
    assert events[0]["event_code"] == "EVT-FUTURE-01"


@pytest.mark.asyncio
async def test_search_events_by_filters(client, admin_headers, user_headers):
    await client.post("/api/events", json={
        "event_code": "EVT-JAZZ-01",
        "name": "Midnight Jazz Night",
        "venue": "Blue Note Club",
        "category": "concert",
        "date_time": future_iso(4),
        "ticket_price": 45.0,
        "seats_available": 60,
    }, headers=admin_headers)

    await client.post("/api/events", json={
        "event_code": "EVT-AI-01",
        "name": "AI Developers Conf",
        "venue": "Tech Park",
        "category": "conference",
        "date_time": future_iso(20),
        "ticket_price": 250.0,
        "seats_available": 200,
    }, headers=admin_headers)

    res = await client.get(
        "/api/events/search",
        params={"category": "concert", "max_price": 100},
        headers=user_headers,
    )
    assert res.status_code == 200
    results = res.json()
    assert len(results) == 1
    assert results[0]["event_code"] == "EVT-JAZZ-01"


@pytest.mark.asyncio
async def test_update_event_and_duplicate_code_check(client, admin_headers):
    e1 = await client.post("/api/events", json={
        "event_code": "EVT-UPD-01",
        "name": "Original Name",
        "venue": "Hall A",
        "category": "theatre",
        "date_time": future_iso(6),
        "ticket_price": 30.0,
        "seats_available": 100,
    }, headers=admin_headers)
    e2 = await client.post("/api/events", json={
        "event_code": "EVT-UPD-02",
        "name": "Second Event",
        "venue": "Hall B",
        "category": "theatre",
        "date_time": future_iso(8),
        "ticket_price": 35.0,
        "seats_available": 100,
    }, headers=admin_headers)

    event1_id = e1.json()["id"]

    # Reject changing event_code to EVT-UPD-02
    conflict_res = await client.put(
        f"/api/events/{event1_id}",
        json={"event_code": "EVT-UPD-02"},
        headers=admin_headers,
    )
    assert conflict_res.status_code == 400

    # Valid update succeeds
    ok_res = await client.put(
        f"/api/events/{event1_id}",
        json={"name": "Updated Play Name", "ticket_price": 50.0},
        headers=admin_headers,
    )
    assert ok_res.status_code == 200
    assert ok_res.json()["name"] == "Updated Play Name"
    assert ok_res.json()["ticket_price"] == 50.0


@pytest.mark.asyncio
async def test_delete_event_admin_only(client, admin_headers, user_headers):
    created = await client.post("/api/events", json={
        "event_code": "EVT-DEL-01",
        "name": "Temp Event",
        "venue": "Arena X",
        "category": "sports",
        "date_time": future_iso(9),
        "ticket_price": 60.0,
        "seats_available": 120,
    }, headers=admin_headers)
    event_id = created.json()["id"]

    forbidden = await client.delete(f"/api/events/{event_id}", headers=user_headers)
    assert forbidden.status_code == 403

    deleted = await client.delete(f"/api/events/{event_id}", headers=admin_headers)
    assert deleted.status_code == 204
