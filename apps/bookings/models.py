from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel
from apps.flights.models import CABIN_CLASS_CHOICES

TRIP_ONE_WAY = "one_way"
TRIP_ROUND_TRIP = "round_trip"
TRIP_MULTI_CITY = "multi_city"

TRIP_TYPE_CHOICES = [
    (TRIP_ONE_WAY, "One Way"),
    (TRIP_ROUND_TRIP, "Round Trip"),
    (TRIP_MULTI_CITY, "Multi-City"),
]

STATUS_PENDING = "pending_payment"
STATUS_CONFIRMED = "confirmed"
STATUS_CANCELLED = "cancelled"
STATUS_COMPLETED = "completed"

BOOKING_STATUS_CHOICES = [
    (STATUS_PENDING, "Pending Payment"),
    (STATUS_CONFIRMED, "Confirmed"),
    (STATUS_CANCELLED, "Cancelled"),
    (STATUS_COMPLETED, "Completed"),
]

PASSENGER_ADULT = "adult"
PASSENGER_CHILD = "child"
PASSENGER_INFANT = "infant"

PASSENGER_TYPE_CHOICES = [
    (PASSENGER_ADULT, "Adult"),
    (PASSENGER_CHILD, "Child"),
    (PASSENGER_INFANT, "Infant"),
]

GENDER_CHOICES = [("M", "Male"), ("F", "Female"), ("X", "Other / Prefer not to say")]


class Booking(TimeStampedModel):
    """The umbrella record for one purchase — one or more flight legs, N passengers."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name="bookings", on_delete=models.CASCADE
    )
    pnr = models.CharField(max_length=8, unique=True, editable=False)
    trip_type = models.CharField(max_length=20, choices=TRIP_TYPE_CHOICES, default=TRIP_ONE_WAY)
    status = models.CharField(max_length=20, choices=BOOKING_STATUS_CHOICES, default=STATUS_PENDING)

    contact_email = models.EmailField()
    contact_phone = models.CharField(max_length=30)

    adults = models.PositiveSmallIntegerField(default=1)
    children = models.PositiveSmallIntegerField(default=0)
    infants = models.PositiveSmallIntegerField(default=0)

    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    addons_total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    taxes = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    currency = models.CharField(max_length=3, default="PKR")

    checked_in_at = models.DateTimeField(blank=True, null=True)
    cancelled_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.pnr

    @property
    def total_passengers(self):
        return self.adults + self.children + self.infants

    @property
    def outbound_leg(self):
        return self.booking_flights.order_by("leg_order").first()

    @property
    def return_leg(self):
        legs = list(self.booking_flights.order_by("leg_order"))
        return legs[1] if len(legs) > 1 and self.trip_type == TRIP_ROUND_TRIP else None

    @property
    def all_legs(self):
        return self.booking_flights.select_related(
            "flight", "flight__origin", "flight__destination", "flight__airline", "flight__aircraft"
        ).order_by("leg_order")

    def recalculate_totals(self, save=True):
        from apps.flights.models import Fare

        fare_total = 0
        for leg in self.booking_flights.all():
            fare = Fare.objects.filter(flight=leg.flight, cabin_class=leg.cabin_class).first()
            if fare:
                fare_total += fare.price * self.total_passengers
        addon_total = sum(ba.subtotal for ba in self.addons.all())
        seat_total = sum(
            r.seat.extra_price for r in self.seat_reservations.select_related("seat").all()
        )
        subtotal = fare_total + seat_total
        taxes = round(float(subtotal) * 0.06, 2)  # flat mock tax/fee rate
        self.subtotal = subtotal
        self.addons_total = addon_total
        self.taxes = taxes
        self.total = float(subtotal) + float(addon_total) + float(taxes)
        if save:
            self.save(update_fields=["subtotal", "addons_total", "taxes", "total", "updated_at"])
        return self.total


class BookingFlight(TimeStampedModel):
    """One flight leg within a booking (outbound, return, or a multi-city segment)."""

    booking = models.ForeignKey(Booking, related_name="booking_flights", on_delete=models.CASCADE)
    flight = models.ForeignKey("flights.Flight", related_name="booking_legs", on_delete=models.PROTECT)
    cabin_class = models.CharField(max_length=20, choices=CABIN_CLASS_CHOICES)
    leg_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["leg_order"]
        unique_together = ("booking", "leg_order")

    def __str__(self):
        return f"{self.booking.pnr} leg {self.leg_order}: {self.flight}"


class Passenger(TimeStampedModel):
    booking = models.ForeignKey(Booking, related_name="passengers", on_delete=models.CASCADE)
    passenger_type = models.CharField(max_length=10, choices=PASSENGER_TYPE_CHOICES, default=PASSENGER_ADULT)

    first_name = models.CharField(max_length=80)
    last_name = models.CharField(max_length=80)
    date_of_birth = models.DateField()
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES)
    nationality = models.CharField(max_length=80)
    passport_number = models.CharField(max_length=30)
    passport_expiry = models.DateField()

    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=30, blank=True)
    emergency_contact_name = models.CharField(max_length=120, blank=True)
    emergency_contact_phone = models.CharField(max_length=30, blank=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.first_name} {self.last_name}"

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"


SEAT_RES_HELD = "held"
SEAT_RES_CONFIRMED = "confirmed"
SEAT_RES_CANCELLED = "cancelled"

SEAT_RESERVATION_STATUS_CHOICES = [
    (SEAT_RES_HELD, "Held"),
    (SEAT_RES_CONFIRMED, "Confirmed"),
    (SEAT_RES_CANCELLED, "Cancelled"),
]


class SeatReservation(TimeStampedModel):
    """Links one passenger to one physical seat on one flight leg.

    Only one reservation with status in {held, confirmed} may exist for a
    given (flight, seat) at any time — this is enforced in
    `apps.bookings.utils.reserve_seat` rather than as a DB constraint,
    because a seat legitimately accumulates many *cancelled* reservation
    rows over its lifetime (one seat can be booked-and-cancelled repeatedly).
    """

    booking = models.ForeignKey(Booking, related_name="seat_reservations", on_delete=models.CASCADE)
    passenger = models.ForeignKey(Passenger, related_name="seat_reservations", on_delete=models.CASCADE)
    flight = models.ForeignKey("flights.Flight", related_name="seat_bookings", on_delete=models.CASCADE)
    seat = models.ForeignKey("flights.Seat", related_name="reservations", on_delete=models.CASCADE)
    status = models.CharField(max_length=12, choices=SEAT_RESERVATION_STATUS_CHOICES, default=SEAT_RES_HELD)
    held_until = models.DateTimeField(blank=True, null=True)

    class Meta:
        indexes = [models.Index(fields=["flight", "seat", "status"])]

    def __str__(self):
        return f"{self.seat.seat_number} → {self.passenger}"


ADDON_BAGGAGE = "baggage"
ADDON_SEAT_UPGRADE = "seat_upgrade"
ADDON_MEAL = "meal"
ADDON_LOUNGE = "lounge"
ADDON_INSURANCE = "insurance"
ADDON_PRIORITY = "priority_boarding"
ADDON_WIFI = "wifi"

ADDON_CATEGORY_CHOICES = [
    (ADDON_BAGGAGE, "Extra Baggage"),
    (ADDON_SEAT_UPGRADE, "Seat Upgrade"),
    (ADDON_MEAL, "Meal"),
    (ADDON_LOUNGE, "Lounge Access"),
    (ADDON_INSURANCE, "Travel Insurance"),
    (ADDON_PRIORITY, "Priority Boarding"),
    (ADDON_WIFI, "Wi-Fi"),
]


class AddOn(TimeStampedModel):
    """Catalog entry for an optional purchasable service."""

    category = models.CharField(max_length=30, choices=ADDON_CATEGORY_CHOICES)
    name = models.CharField(max_length=120)
    description = models.CharField(max_length=255)
    icon = models.CharField(max_length=50, default="fa-suitcase", help_text="Font Awesome icon class suffix")
    image_url = models.URLField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["category", "price"]

    def __str__(self):
        return self.name


class BookingAddOn(TimeStampedModel):
    booking = models.ForeignKey(Booking, related_name="addons", on_delete=models.CASCADE)
    addon = models.ForeignKey(AddOn, related_name="purchases", on_delete=models.PROTECT)
    passenger = models.ForeignKey(
        Passenger, related_name="addons", on_delete=models.CASCADE, blank=True, null=True
    )
    flight = models.ForeignKey(
        "flights.Flight", related_name="addon_purchases", on_delete=models.CASCADE, blank=True, null=True
    )
    quantity = models.PositiveSmallIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.addon.name} x{self.quantity} — {self.booking.pnr}"

    @property
    def subtotal(self):
        return self.unit_price * self.quantity
