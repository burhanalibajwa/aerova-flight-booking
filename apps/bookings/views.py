from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.flights.models import Flight, Seat
from apps.notifications.models import Notification, TYPE_BOOKING_CONFIRMED

from .forms import ContactDetailsForm, ManageBookingLookupForm, PassengerFormSet
from .models import (
    AddOn,
    Booking,
    BookingAddOn,
    BookingFlight,
    Passenger,
    STATUS_CANCELLED,
    STATUS_CONFIRMED,
    STATUS_PENDING,
    TRIP_ROUND_TRIP,
)
from .utils import generate_pnr, reserve_seat, SeatUnavailableError

WIZARD_KEY = "booking_wizard"


def _get_wizard(request):
    return request.session.get(WIZARD_KEY, {})


def _save_wizard(request, data):
    request.session[WIZARD_KEY] = data
    request.session.modified = True


@login_required
def select_flight(request, flight_id):
    """Called from the search-results page when the user clicks 'Select Flight'."""
    flight = get_object_or_404(Flight, pk=flight_id)
    cabin_class = request.GET.get("cabin_class", "economy")
    trip_type = request.GET.get("trip_type", "one_way")
    leg = request.GET.get("leg", "outbound")
    adults = request.GET.get("adults", 1)
    children = request.GET.get("children", 0)
    infants = request.GET.get("infants", 0)
    departure_date = request.GET.get("departure_date")
    return_date = request.GET.get("return_date")

    wizard = _get_wizard(request) if leg == "return" else {}
    legs = wizard.get("legs", [])
    legs.append({"flight_id": flight.id, "cabin_class": cabin_class})

    wizard.update(
        {
            "trip_type": trip_type,
            "cabin_class": cabin_class,
            "adults": int(adults),
            "children": int(children),
            "infants": int(infants),
            "legs": legs,
        }
    )
    _save_wizard(request, wizard)

    if trip_type == TRIP_ROUND_TRIP and leg == "outbound":
        params = (
            f"origin={flight.destination.code}&destination={flight.origin.code}"
            f"&departure_date={departure_date}&return_date={return_date}"
            f"&cabin_class={cabin_class}&trip_type={trip_type}&leg=return"
            f"&adults={adults}&children={children}&infants={infants}"
        )
        messages.info(request, f"Outbound flight {flight.flight_number} selected. Now choose your return flight.")
        return redirect(f"{reverse('flights:results')}?{params}")

    return redirect("bookings:passenger_info")


@login_required
def passenger_info(request):
    wizard = _get_wizard(request)
    if not wizard.get("legs"):
        messages.error(request, "Please search and select a flight before continuing.")
        return redirect("flights:search")

    total = wizard["adults"] + wizard["children"] + wizard["infants"]
    initial = []
    for i in range(wizard["adults"]):
        initial.append({"passenger_type": "adult"})
    for i in range(wizard["children"]):
        initial.append({"passenger_type": "child"})
    for i in range(wizard["infants"]):
        initial.append({"passenger_type": "infant"})

    if request.method == "POST":
        formset = PassengerFormSet(request.POST, initial=initial)
        contact_form = ContactDetailsForm(request.POST)
        if formset.is_valid() and contact_form.is_valid():
            booking = Booking.objects.create(
                user=request.user,
                pnr=generate_pnr(),
                trip_type=wizard["trip_type"],
                status=STATUS_PENDING,
                contact_email=contact_form.cleaned_data["contact_email"],
                contact_phone=contact_form.cleaned_data["contact_phone"],
                adults=wizard["adults"],
                children=wizard["children"],
                infants=wizard["infants"],
            )
            for order, leg in enumerate(wizard["legs"]):
                BookingFlight.objects.create(
                    booking=booking,
                    flight_id=leg["flight_id"],
                    cabin_class=leg["cabin_class"],
                    leg_order=order,
                )
            for form in formset:
                data = form.cleaned_data
                Passenger.objects.create(booking=booking, **data)

            booking.recalculate_totals()
            wizard["booking_id"] = booking.id
            _save_wizard(request, wizard)
            return redirect("bookings:seat_selection")
    else:
        formset = PassengerFormSet(initial=initial)
        contact_form = ContactDetailsForm(
            initial={"contact_email": request.user.email, "contact_phone": getattr(request.user.profile, "phone", "")}
        )

    flights = Flight.objects.filter(id__in=[leg["flight_id"] for leg in wizard["legs"]]).select_related(
        "origin", "destination", "airline"
    )
    saved_passengers_data = [
        {
            "id": t.id,
            "first_name": t.first_name,
            "last_name": t.last_name,
            "date_of_birth": t.date_of_birth.isoformat(),
            "gender": t.gender,
            "nationality": t.nationality,
            "passport_number": t.passport_number,
            "passport_expiry": t.passport_expiry.isoformat(),
        }
        for t in request.user.saved_passengers.all()
    ]
    return render(
        request,
        "bookings/passenger_info.html",
        {
            "formset": formset,
            "contact_form": contact_form,
            "flights": flights,
            "saved_passengers": request.user.saved_passengers.all(),
            "saved_passengers_data": saved_passengers_data,
            "wizard": wizard,
        },
    )


def _get_active_booking(request):
    wizard = _get_wizard(request)
    booking_id = wizard.get("booking_id")
    if not booking_id:
        return None
    return Booking.objects.filter(id=booking_id, user=request.user, status=STATUS_PENDING).first()


@login_required
def seat_selection(request):
    booking = _get_active_booking(request)
    if not booking:
        messages.error(request, "Your booking session has expired. Please search again.")
        return redirect("flights:search")

    legs = list(booking.all_legs)
    passengers = list(booking.passengers.all())
    return render(
        request,
        "bookings/seat_selection.html",
        {"booking": booking, "legs": legs, "passengers": passengers},
    )


@login_required
def seat_map_json(request, flight_id):
    """Returns the seat map for one flight leg as JSON for the interactive seat grid."""
    flight = get_object_or_404(Flight, pk=flight_id)
    seats = flight.seats.filter(is_active=True).order_by("row", "column")
    reservations = {
        r.seat_id: r for r in flight.seat_bookings.filter(status__in=["held", "confirmed"]).select_related("passenger")
    }
    booking = _get_active_booking(request)
    my_passenger_ids = set(booking.passengers.values_list("id", flat=True)) if booking else set()

    data = []
    for seat in seats:
        reservation = reservations.get(seat.id)
        if reservation:
            status = "mine" if reservation.passenger_id in my_passenger_ids else "occupied"
            passenger_id = reservation.passenger_id if status == "mine" else None
        else:
            status = "available"
            passenger_id = None
        data.append(
            {
                "id": seat.id,
                "seat_number": seat.seat_number,
                "row": seat.row,
                "column": seat.column,
                "cabin_class": seat.cabin_class,
                "seat_type": seat.seat_type,
                "extra_price": str(seat.extra_price),
                "status": status,
                "passenger_id": passenger_id,
            }
        )
    return JsonResponse({"flight_id": flight.id, "seats": data})


@login_required
@require_POST
def reserve_seat_ajax(request):
    booking = _get_active_booking(request)
    if not booking:
        return JsonResponse({"ok": False, "error": "Booking session expired."}, status=400)

    flight_id = request.POST.get("flight_id")
    seat_id = request.POST.get("seat_id")
    passenger_id = request.POST.get("passenger_id")

    flight = get_object_or_404(Flight, pk=flight_id)
    seat = get_object_or_404(Seat, pk=seat_id, flight=flight)
    passenger = get_object_or_404(Passenger, pk=passenger_id, booking=booking)

    try:
        reservation = reserve_seat(booking=booking, passenger=passenger, flight=flight, seat=seat)
    except SeatUnavailableError as exc:
        return JsonResponse({"ok": False, "error": str(exc)}, status=409)

    booking.recalculate_totals()
    return JsonResponse(
        {
            "ok": True,
            "seat_number": seat.seat_number,
            "extra_price": str(seat.extra_price),
            "booking_total": str(booking.total),
        }
    )


@login_required
def addons(request):
    booking = _get_active_booking(request)
    if not booking:
        messages.error(request, "Your booking session has expired. Please search again.")
        return redirect("flights:search")

    catalog = AddOn.objects.filter(is_active=True)

    if request.method == "POST":
        booking.addons.all().delete()
        for addon in catalog:
            quantity = int(request.POST.get(f"addon_{addon.id}", 0) or 0)
            if quantity > 0:
                BookingAddOn.objects.create(
                    booking=booking, addon=addon, quantity=quantity, unit_price=addon.price
                )
        booking.recalculate_totals()
        return redirect("bookings:review")

    selected = {ba.addon_id: ba.quantity for ba in booking.addons.all()}
    for addon in catalog:
        addon.initial_qty = selected.get(addon.id, 0)
    return render(request, "bookings/addons.html", {"booking": booking, "catalog": catalog})


@login_required
def review(request):
    booking = _get_active_booking(request)
    if not booking:
        messages.error(request, "Your booking session has expired. Please search again.")
        return redirect("flights:search")
    return render(
        request,
        "bookings/review.html",
        {
            "booking": booking,
            "legs": booking.all_legs,
            "passengers": booking.passengers.all(),
            "seat_reservations": booking.seat_reservations.filter(status="held").select_related("seat", "passenger", "flight"),
            "booking_addons": booking.addons.select_related("addon"),
        },
    )


@login_required
def confirmation(request, pnr):
    booking = get_object_or_404(Booking, pnr=pnr, user=request.user)
    if WIZARD_KEY in request.session:
        del request.session[WIZARD_KEY]
    return render(request, "bookings/confirmation.html", {"booking": booking})


# ---------------------------------------------------------------------
# Manage Booking (public lookup by PNR + last name)
# ---------------------------------------------------------------------

def manage_lookup(request):
    if request.method == "POST":
        form = ManageBookingLookupForm(request.POST)
        if form.is_valid():
            pnr = form.cleaned_data["pnr"]
            last_name = form.cleaned_data["last_name"]
            booking = Booking.objects.filter(pnr=pnr, passengers__last_name__iexact=last_name).first()
            if booking:
                request.session[f"managed_{pnr}"] = True
                return redirect("bookings:manage_detail", pnr=pnr)
            messages.error(request, "We couldn't find a booking with that reference and last name.")
    else:
        form = ManageBookingLookupForm()
    return render(request, "bookings/manage_lookup.html", {"form": form})


def _verify_managed_access(request, booking):
    if request.user.is_authenticated and booking.user_id == request.user.id:
        return True
    return request.session.get(f"managed_{booking.pnr}", False)


def manage_detail(request, pnr):
    booking = get_object_or_404(Booking, pnr=pnr)
    if not _verify_managed_access(request, booking):
        messages.error(request, "Please verify your booking reference and last name first.")
        return redirect("bookings:manage_lookup")
    return render(
        request,
        "bookings/manage_detail.html",
        {
            "booking": booking,
            "legs": booking.all_legs,
            "passengers": booking.passengers.all(),
            "seat_reservations": booking.seat_reservations.filter(status="confirmed").select_related("seat", "passenger"),
            "payment": booking.payments.filter(status="success").first(),
        },
    )


@require_POST
def cancel_booking(request, pnr):
    booking = get_object_or_404(Booking, pnr=pnr)
    if not _verify_managed_access(request, booking):
        messages.error(request, "Please verify your booking reference and last name first.")
        return redirect("bookings:manage_lookup")

    now = timezone.now()
    outbound = booking.outbound_leg
    if outbound and (outbound.flight.departure_time - now) < timedelta(hours=0):
        messages.error(request, "This flight has already departed and cannot be cancelled.")
        return redirect("bookings:manage_detail", pnr=pnr)

    booking.status = STATUS_CANCELLED
    booking.cancelled_at = now
    booking.save(update_fields=["status", "cancelled_at", "updated_at"])
    booking.seat_reservations.update(status="cancelled")

    if booking.user_id:
        Notification.objects.create(
            user_id=booking.user_id,
            notification_type=TYPE_BOOKING_CONFIRMED,
            title="Booking Cancelled",
            message=f"Your booking {booking.pnr} has been cancelled.",
            booking=booking,
        )
    messages.success(request, f"Booking {booking.pnr} has been cancelled.")
    return redirect("bookings:manage_detail", pnr=pnr)


# ---------------------------------------------------------------------
# Online Check-in
# ---------------------------------------------------------------------

def checkin_lookup(request):
    if request.method == "POST":
        form = ManageBookingLookupForm(request.POST)
        if form.is_valid():
            pnr = form.cleaned_data["pnr"]
            last_name = form.cleaned_data["last_name"]
            booking = Booking.objects.filter(
                pnr=pnr, passengers__last_name__iexact=last_name, status=STATUS_CONFIRMED
            ).first()
            if booking:
                request.session[f"managed_{pnr}"] = True
                return redirect("bookings:checkin_detail", pnr=pnr)
            messages.error(request, "We couldn't find a confirmed booking with that reference and last name.")
    else:
        form = ManageBookingLookupForm()
    return render(request, "bookings/checkin_lookup.html", {"form": form})


def checkin_detail(request, pnr):
    from django.conf import settings
    from apps.tickets.services import issue_boarding_passes

    booking = get_object_or_404(Booking, pnr=pnr)
    if not _verify_managed_access(request, booking):
        messages.error(request, "Please verify your booking reference and last name first.")
        return redirect("bookings:checkin_lookup")

    now = timezone.now()
    eligible_legs = []
    for leg in booking.all_legs:
        opens = leg.flight.departure_time - timedelta(hours=settings.CHECKIN_OPENS_HOURS_BEFORE)
        closes = leg.flight.departure_time - timedelta(hours=settings.CHECKIN_CLOSES_HOURS_BEFORE)
        already_done = leg.boarding_passes.filter(is_checked_in=True).exists()
        eligible_legs.append(
            {
                "leg": leg,
                "window_open": opens <= now <= closes,
                "already_checked_in": already_done,
                "opens_at": opens,
                "closes_at": closes,
            }
        )

    if request.method == "POST":
        leg_id = request.POST.get("booking_flight_id")
        target = next((e for e in eligible_legs if str(e["leg"].id) == leg_id), None)
        if not target:
            messages.error(request, "Invalid flight selection.")
        elif not target["window_open"]:
            messages.error(request, "Check-in is not currently open for this flight.")
        else:
            issue_boarding_passes(booking=booking, booking_flight=target["leg"])
            booking.checked_in_at = now
            booking.save(update_fields=["checked_in_at", "updated_at"])
            messages.success(request, "Check-in complete. You're ready to fly.")
            return redirect("bookings:checkin_detail", pnr=pnr)

    return render(
        request,
        "bookings/checkin_detail.html",
        {"booking": booking, "eligible_legs": eligible_legs, "passengers": booking.passengers.all()},
    )
