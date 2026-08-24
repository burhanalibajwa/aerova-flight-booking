# AEROVA — Premium Airline Booking Platform

> **"Your Journey Begins Above the Clouds."**

AEROVA is a complete, full-stack airline ticket booking platform built with Django and PostgreSQL,
paired with a cinematic, GSAP-animated frontend inspired by premium storytelling websites. It is a
fully working application — every button, form, and flow is backed by real database operations. There
is no mock frontend layered over fake data: searching, booking, paying, and checking in all persist to
PostgreSQL and generate real PDF tickets and boarding passes.

---

## 1. Features

- **Cinematic frontend**: full-screen animated hero, numbered "chapter" scroll navigation, custom
  cursor, animated page-load screen, GSAP/ScrollTrigger scroll reveals, horizontal pinned galleries,
  magnetic buttons, tilt cards, and MPA-safe page transitions.
- **Flight search & results**: round-trip / one-way / multi-city search, live filtering (airline, stops,
  price, time of day), sorting (best, cheapest, fastest, departure, arrival).
- **Full booking wizard**: passenger information (dynamic per-passenger forms with age/passport
  validation), interactive AJAX seat map (first/business/premium/economy, exit rows, premium seats),
  add-on marketplace (baggage, meals, lounge, insurance, priority boarding, Wi-Fi), price review, and a
  mock-but-realistic payment checkout.
- **Digital tickets & boarding passes**: real PDF generation (ReportLab) with embedded QR codes,
  downloadable and printable.
- **Accounts**: registration, login/logout, password reset via email, profile management, saved
  travelers, notifications, and a full trip dashboard (upcoming / past trips).
- **Manage Booking & Online Check-in**: public PNR + last-name lookup, cancellation, and a real
  check-in flow that issues boarding passes within the correct time window.
- **REST API** (Django REST Framework) covering flights, search, bookings, payments, check-in,
  destinations, and tickets.
- **Admin panel** fully configured for every model, with search, filters, and inlines.
- **Realistic seed data**: 13 airports, an AEROVA fleet (A320/A330/A350/787), two weeks of scheduled
  flights with fares and seat maps, 10 destination pages, special offers, and an add-on catalog.

---

## 2. Technology Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.12+ (targets 3.13), Django 5.1 |
| Database | PostgreSQL 16 |
| API | Django REST Framework |
| PDF / QR | ReportLab, `qrcode` |
| Frontend | HTML5, CSS3 (custom design system, no framework), vanilla ES6 modules |
| Animation | GSAP + ScrollTrigger, Lenis (smooth scroll) |
| Icons / Fonts | Font Awesome, Google Fonts (Fraunces + Manrope + JetBrains Mono) |

---

## 3. Requirements

- Python 3.12 or newer (3.13 supported)
- PostgreSQL 14+ (or use the SQLite fallback for a zero-config trial run — see below)
- pip / venv

---

## 4. Installation

### 4.1 Clone and create a virtual environment

```bash
cd aerova
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 4.2 Configure environment variables

```bash
cp .env.example .env
```

Open `.env` and set a real `DJANGO_SECRET_KEY` (any long random string). For the fastest possible
start with **no database setup at all**, set:

```
USE_SQLITE=True
```

This is great for a first look at the project. For the full experience (and to match the project's
intended architecture), set up PostgreSQL instead — see below.

### 4.3 Set up PostgreSQL

```bash
# In psql, or any Postgres client:
CREATE USER aerova_user WITH PASSWORD 'your-password-here';
CREATE DATABASE aerova_db OWNER aerova_user;
```

Then in `.env`:

```
USE_SQLITE=False
DB_NAME=aerova_db
DB_USER=aerova_user
DB_PASSWORD=your-password-here
DB_HOST=127.0.0.1
DB_PORT=5432
```

### 4.4 Run migrations

```bash
python manage.py migrate
```

### 4.5 Load demo data

This single command populates airports, the AEROVA fleet, two weeks of scheduled flights (with fares
and full seat maps), destinations, special offers, and the add-on catalog. It also creates a demo
traveler account.

```bash
python manage.py seed_data
```

Demo login: **username** `demo.traveler` / **password** `AerovaDemo123!` (development/demo only —
change or remove this account before any real deployment).

### 4.6 Create an admin account

```bash
python manage.py createsuperuser
```

### 4.7 Run the server

```bash
python manage.py runserver
```

Visit `http://127.0.0.1:8000/`. The admin panel is at `/admin/`.

---

## 5. Running Tests

A full integration test suite covers the entire booking funnel (search → select → passenger info →
seat selection → add-ons → review → payment → ticket PDF):

```bash
python manage.py test apps.bookings
```

---

## 6. Project Structure

```
aerova/
├── manage.py
├── config/                    # Django project settings, root URLs, WSGI/ASGI
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── apps/
│   ├── core/                  # Homepage, offers, contact form, shared middleware/context
│   ├── accounts/               # Auth, profile, saved travelers
│   ├── flights/                # Airports, airlines, aircraft, flights, fares, seats, search engine
│   ├── destinations/           # Destination marketing pages
│   ├── bookings/                # The booking wizard, PNR logic, manage booking, check-in
│   ├── payments/                # Mock payment gateway + checkout
│   ├── tickets/                 # PDF ticket & boarding pass generation
│   ├── notifications/           # In-app notifications
│   └── api/                     # DRF serializers, viewsets, routers
├── templates/                   # All HTML templates, mirroring the app structure
├── static/
│   ├── css/                     # variables, base, navbar, footer, animations, + one file per feature
│   └── js/                      # ES6 modules, one per feature (see below)
├── media/                        # Uploaded/generated files (tickets, boarding passes) — gitignored
├── requirements.txt
├── .env.example
└── .gitignore
```

### Booking data model (the short version)

```
Booking ──< BookingFlight >── Flight ── Airport / Airline / Aircraft
   │                                     │
   ├──< Passenger                        └──< Fare (per cabin class)
   │        │                            └──< Seat
   │        └──< SeatReservation ──── Seat
   │
   ├──< BookingAddOn ──── AddOn (catalog)
   ├──< Payment
   └──< Ticket (one per passenger) ──< BoardingPass (one per passenger per flight leg, issued at check-in)
```

A `Booking` can hold multiple `BookingFlight` legs (ordered by `leg_order`), which is how one-way,
round-trip, and multi-city itineraries are all represented with the same schema.

---

## 7. Animation Architecture

The frontend is a classic multi-page Django app (not a SPA), but is built to *feel* like a single
cinematic experience:

- **`static/js/main.js`** is the single entry point. It registers GSAP/ScrollTrigger, boots Lenis
  smooth scroll, and calls every feature module's `init...()` function. Each module checks for its own
  DOM elements before doing anything, so it is always safe to call all of them on every page — there is
  no per-page script wiring to maintain.
- **Loading screen** (`loader.js`): plays a full cinematic entrance once per browser session
  (tracked via `sessionStorage`), then falls back to a fast, quiet fade on subsequent page loads within
  the same session so the experience never feels slow.
- **Page transitions** (`page-transitions.js`): since this is a server-rendered MPA, "transitions"
  are achieved by intercepting internal link clicks, playing a cover animation, and only then
  navigating — the incoming page's own loader picks up seamlessly because both use the same navy overlay.
- **Chapter navigation** (`chapters.js`): a fixed vertical progress indicator on the homepage that
  tracks scroll position across the numbered sections (`[data-chapter]`), with a small plane icon
  marking progress — a literal "flight progress bar" tied to the page's storytelling structure.
- **`animations.js`** provides shared, reusable primitives (scroll-batched reveals, character/line
  text splitting, magnetic buttons, 3D tilt cards, animated counters) used across every page.
- Feature-specific modules (`hero.js`, `destinations.js`, `fleet.js`, `flight-search.js`,
  `seat-selection.js`, `booking.js`, `checkout.js`, `dashboard.js`, `ticket.js`) each own one part of
  the experience.
- **Accessibility**: everything respects `prefers-reduced-motion`; the custom cursor is disabled on
  touch devices; all interactive elements remain keyboard-operable.

---

## 8. API Documentation

Base path: `/api/`. Session authentication is used (log in via the normal website first, or use DRF's
browsable API login at `/api/` in a browser).

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/flights/` | List active flights |
| GET | `/api/flights/<id>/` | Flight detail |
| POST | `/api/flights/search/` | Structured search: `{origin, destination, departure_date, cabin_class, sort}` |
| GET | `/api/destinations/` | List destinations |
| GET | `/api/destinations/<slug>/` | Destination detail |
| GET | `/api/bookings/` | The authenticated user's bookings |
| POST | `/api/bookings/` | Create a booking from a selected itinerary |
| GET | `/api/bookings/<id>/` | Booking detail |
| POST | `/api/bookings/<id>/cancel/` | Cancel a booking |
| POST | `/api/payment/` | Charge the mock gateway and confirm a pending booking |
| POST | `/api/check-in/` | Check in and issue boarding passes: `{pnr, last_name, booking_flight_id}` |
| GET | `/api/tickets/<id>/` | Ticket detail (owner only) |

All endpoints validate input via DRF serializers and return standard DRF error payloads on invalid
data. Flight search and payment endpoints are rate-limited (`ScopedRateThrottle`).

---

## 9. Security Notes

- No real payment processing occurs anywhere in this project. `apps/payments/services.py` implements
  a self-contained `MockPaymentGateway` — swap it for a real processor by writing a new class with the
  same `charge()` signature.
- Card numbers and CVVs are used only in-memory for one function call to derive a masked last-4 and
  brand; **the raw values are never written to the database or logs.**
- All secrets are read from environment variables via `.env` (see `.env.example`); nothing is
  hardcoded in source.
- CSRF protection is enabled project-wide; all state-changing endpoints require it.
- `DEBUG=True` is only intended for local development — the settings module automatically enables
  HTTPS redirection, secure cookies, and HSTS when `DJANGO_DEBUG=False`.

---

## 10. Deployment Notes

This project ships configured for local development. For production:

1. Set `DJANGO_DEBUG=False` and a strong, unique `DJANGO_SECRET_KEY`.
2. Set `DJANGO_ALLOWED_HOSTS` to your real domain(s).
3. Point `DB_*` variables at your production PostgreSQL instance (`USE_SQLITE=False`).
4. Run `python manage.py collectstatic` and serve `/staticfiles/` via your web server or a CDN
   (e.g. WhiteNoise, nginx, or a cloud storage backend).
5. Serve `/media/` (generated tickets/boarding passes) from persistent storage — a single-server
   filesystem is fine for a demo, but use object storage (S3-compatible) for anything long-lived.
6. Run behind a real WSGI/ASGI server (gunicorn/uvicorn) behind a reverse proxy, not `runserver`.
7. Configure a real `EMAIL_*` backend for password-reset emails (the project uses Django's console
   backend in debug mode, which only prints emails to the terminal).
8. Replace the demo account and any test data before going live.

---

## 11. Troubleshooting

**`django.db.utils.OperationalError: connection to server ... failed`**
PostgreSQL isn't running or your `.env` credentials don't match. Either start Postgres and re-check
`DB_*` values, or set `USE_SQLITE=True` in `.env` for a zero-dependency trial run.

**No flights show up in search results**
The seed command generates flights only for a rolling window starting *today* (`--days 14` by
default). If your system clock has moved past the seeded window, re-run:
```bash
python manage.py seed_data --days 14
```
This is safe to re-run — it regenerates the flight schedule without duplicating airports, destinations,
or the add-on catalog.

**Static files (CSS/animations) don't appear to load**
In development, `DEBUG=True` serves static files automatically. In production, run
`python manage.py collectstatic` and make sure your web server serves `STATIC_ROOT`.

**PDF ticket downloads fail or 404**
Tickets are only generated when a booking's payment succeeds (`apps/tickets/services.py`). Check that
`MEDIA_ROOT` is writable by the application process.

**Password reset emails never arrive**
In development, emails are printed to the console (`EMAIL_BACKEND` = console backend when
`DJANGO_DEBUG=True`). Check your terminal output for the reset link. Configure real `EMAIL_*` settings
for production.

---

## 12. Design Credits & Disclaimers

AEROVA is a fictional airline created for this project. Its visual and interaction design draws
*inspiration* from cinematic, chapter-based storytelling websites (full-screen sections, scroll-driven
reveals, minimal luxury typography) without copying any specific site's branding, imagery, or copy.
Photography used throughout is sourced from Unsplash for demonstration purposes.

© AEROVA Airlines. This is a demonstration project and not a real airline.
