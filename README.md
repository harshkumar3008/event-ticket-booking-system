# EventPass — Full-Stack Event Ticket Booking System

A full-stack Event Ticket Booking System built using **Test-Driven Development (TDD)** with a **FastAPI + MongoDB** RESTful backend (`server/`) and a **React + Vite + Tailwind CSS** single-page frontend (`client/`).

---

## Architecture & Tech Stack

- **Server (`server/`):** Python 3.11+, FastAPI, Motor (Async MongoDB driver), PyJWT, Bcrypt, Pydantic v2
- **Database:** MongoDB (persistent collections for `users`, `events`, and `bookings` with atomic conditional seat updates)
- **Client (`client/`):** React 19, Vite, Tailwind CSS, Axios, Lucide Icons
- **Testing:** Pytest & `pytest-asyncio` with HTTPX `AsyncClient` against an isolated MongoDB test database

---

## Features & Business Rules Implemented

1. **Authentication & Role-Based Access Control (`POST /api/auth/register`, `POST /api/auth/login`)**
   - Passwords hashed using `bcrypt`; stateless JWT bearer tokens issued upon login.
   - Role guards (`get_current_user` and `require_admin`) enforce attendee vs. organizer permissions.
2. **Event Management (`/api/events`)**
   - **Admin Only:** Create (`POST`), update (`PUT`), and delete (`DELETE`) events.
   - **Unique Event Codes:** Enforced on both creation and updates; duplicates return `HTTP 400`.
   - **Upcoming Events & Search:** `GET /api/events` filters out past events; `GET /api/events/search` supports multi-criteria filtering by `name`, `venue`, `category`, `start_date`/`end_date`, and `min_price`/`max_price`.
3. **Ticket Booking & Cancellation (`/api/events/:id/book`, `/api/bookings/me`, `/api/bookings/:id/cancel`)**
   - Atomic seat decrement (`seats_available >= tickets`) prevents overbooking under concurrent requests.
   - Validates integer ticket counts (`>= 1`), rejects sold-out or past events, and snapshots `total_price = ticket_price * tickets` at booking time.
   - **Admin Seat Allocation (`POST /api/events/:id/add-seats`):** Dynamically adds seats to existing events.
   - **Cancellations:** Permitted only by the booking owner before event start time; restores tickets to `seats_available` and prevents duplicate cancellations.

---

## Project Structure

```text
event-ticket-booking-system/
├── client/                  # React + Vite + Tailwind CSS frontend
│   ├── src/
│   │   ├── api/             # Axios API client configuration
│   │   ├── components/      # Navbar, EventCard, BookingModal
│   │   ├── context/         # AuthContext for JWT session state
│   │   └── pages/           # Login, Register, EventsDashboard, MyBookings, AdminPanel
│   └── package.json
├── server/                  # FastAPI + Motor async backend
│   ├── app/
│   │   ├── api/             # Auth, Events, and Bookings route handlers
│   │   ├── core/            # Config, MongoDB connection, JWT security & role dependencies
│   │   ├── schemas/         # Pydantic v2 request/response models
│   │   └── services/        # Business logic & atomic MongoDB operations
│   ├── tests/               # Pytest async integration test suite
│   └── requirements.txt
└── screenshots/             # Application UI & test suite verification screenshots
