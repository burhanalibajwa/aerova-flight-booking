"""Query helpers that turn a validated search into a ranked list of flights."""

from datetime import datetime, time

from django.db.models import Q
from django.utils import timezone

from .models import Fare, Flight


def search_flights(*, origin, destination, departure_date, cabin_class, request_params=None):
    """Return a queryset of Flights on the given route/day that still have fare inventory."""
    start = timezone.make_aware(datetime.combine(departure_date, time.min))
    end = timezone.make_aware(datetime.combine(departure_date, time.max))

    qs = (
        Flight.objects.filter(
            origin=origin,
            destination=destination,
            departure_time__range=(start, end),
            is_active=True,
        )
        .select_related("airline", "aircraft", "origin", "destination")
        .prefetch_related("fares")
    )

    qs = qs.filter(fares__cabin_class=cabin_class, fares__seats_available__gt=0).distinct()

    request_params = request_params or {}

    # --- Filters -----------------------------------------------------
    airlines = request_params.getlist("airline") if hasattr(request_params, "getlist") else None
    if airlines:
        qs = qs.filter(airline__code__in=airlines)

    stops = request_params.getlist("stops") if hasattr(request_params, "getlist") else None
    if stops:
        stop_q = Q()
        if "0" in stops:
            stop_q |= Q(stops=0)
        if "1" in stops:
            stop_q |= Q(stops=1)
        if "2+" in stops:
            stop_q |= Q(stops__gte=2)
        qs = qs.filter(stop_q)

    max_price = request_params.get("max_price")
    if max_price:
        try:
            qs = qs.filter(fares__cabin_class=cabin_class, fares__price__lte=float(max_price))
        except (TypeError, ValueError):
            pass

    departure_window = request_params.get("departure_window")
    qs = _apply_time_window(qs, "departure_time", departure_window)

    arrival_window = request_params.get("arrival_window")
    qs = _apply_time_window(qs, "arrival_time", arrival_window)

    # --- Sorting -------------------------------------------------------
    sort = request_params.get("sort", "best")
    flights = list(qs)
    for flight in flights:
        flight.selected_fare = flight.fare_for(cabin_class)

    flights = [f for f in flights if f.selected_fare is not None]

    if sort == "cheapest":
        flights.sort(key=lambda f: f.selected_fare.price)
    elif sort == "fastest":
        flights.sort(key=lambda f: f.duration)
    elif sort == "departure":
        flights.sort(key=lambda f: f.departure_time)
    elif sort == "arrival":
        flights.sort(key=lambda f: f.arrival_time)
    else:  # "best" — a light weighted score of price + duration
        if flights:
            max_price_val = max(float(f.selected_fare.price) for f in flights) or 1
            max_duration = max(f.duration.total_seconds() for f in flights) or 1
            flights.sort(
                key=lambda f: (float(f.selected_fare.price) / max_price_val) * 0.6
                + (f.duration.total_seconds() / max_duration) * 0.4
            )

    return flights


def _apply_time_window(qs, field, window):
    ranges = {
        "morning": (time(5, 0), time(11, 59)),
        "afternoon": (time(12, 0), time(16, 59)),
        "evening": (time(17, 0), time(20, 59)),
        "night": (time(21, 0), time(4, 59)),
    }
    if not window or window not in ranges:
        return qs
    start_t, end_t = ranges[window]
    if window == "night":
        return qs.filter(Q(**{f"{field}__time__gte": start_t}) | Q(**{f"{field}__time__lte": end_t}))
    return qs.filter(**{f"{field}__time__gte": start_t, f"{field}__time__lte": end_t})


def available_airlines_for(flights):
    seen = {}
    for f in flights:
        seen[f.airline.code] = f.airline.name
    return sorted(seen.items(), key=lambda kv: kv[1])
