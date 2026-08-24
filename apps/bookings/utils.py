import random
import string
from datetime import timedelta

from django.conf import settings
from django.utils import timezone

AMBIGUOUS_CHARS = set("0O1I")
SAFE_CHARS = "".join(c for c in string.ascii_uppercase + string.digits if c not in AMBIGUOUS_CHARS)


def generate_pnr():
    """Generate a unique 6-character booking reference, e.g. 'AV7X92'."""
    from .models import Booking

    while True:
        code = "".join(random.choices(SAFE_CHARS, k=6))
        if not Booking.objects.filter(pnr=code).exists():
            return code


class SeatUnavailableError(Exception):
    pass


def reserve_seat(*, booking, passenger, flight, seat):
    """Assign `seat` to `passenger` on `flight`, releasing any seat they held before.

    Raises SeatUnavailableError if the seat is already held/confirmed by
    someone else. Safe to call repeatedly (e.g. the user changes their mind
    in the seat map) — it simply moves the passenger's hold to the new seat.
    """
    from .models import SEAT_RES_CONFIRMED, SEAT_RES_HELD, SeatReservation

    if seat.flight_id != flight.id:
        raise SeatUnavailableError("That seat does not belong to this flight.")

    active_on_seat = (
        SeatReservation.objects.filter(flight=flight, seat=seat, status__in=[SEAT_RES_HELD, SEAT_RES_CONFIRMED])
        .exclude(passenger=passenger)
        .exists()
    )
    if active_on_seat:
        raise SeatUnavailableError(f"Seat {seat.seat_number} was just taken by another passenger.")

    # Release any seat this passenger currently holds on this flight.
    SeatReservation.objects.filter(
        flight=flight, passenger=passenger, status__in=[SEAT_RES_HELD, SEAT_RES_CONFIRMED]
    ).update(status="cancelled")

    hold_minutes = getattr(settings, "BOOKING_HOLD_MINUTES", 20)
    reservation = SeatReservation.objects.create(
        booking=booking,
        passenger=passenger,
        flight=flight,
        seat=seat,
        status=SEAT_RES_HELD,
        held_until=timezone.now() + timedelta(minutes=hold_minutes),
    )
    return reservation


def release_seat(*, passenger, flight):
    from .models import SEAT_RES_CONFIRMED, SEAT_RES_HELD, SeatReservation

    SeatReservation.objects.filter(
        flight=flight, passenger=passenger, status__in=[SEAT_RES_HELD, SEAT_RES_CONFIRMED]
    ).update(status="cancelled")


def confirm_booking_seats(booking):
    from .models import SEAT_RES_CONFIRMED, SEAT_RES_HELD

    booking.seat_reservations.filter(status=SEAT_RES_HELD).update(status=SEAT_RES_CONFIRMED, held_until=None)
