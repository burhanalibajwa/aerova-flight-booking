from django.core.validators import MinValueValidator
from django.db import models

from apps.core.models import TimeStampedModel


class Airport(TimeStampedModel):
    code = models.CharField(max_length=3, unique=True, help_text="IATA code, e.g. LHE")
    name = models.CharField(max_length=150)
    city = models.CharField(max_length=100)
    country = models.CharField(max_length=100)
    timezone = models.CharField(max_length=64, default="UTC")

    class Meta:
        ordering = ["city"]

    def __str__(self):
        return f"{self.code} — {self.city}"


class Airline(TimeStampedModel):
    code = models.CharField(max_length=3, unique=True, help_text="e.g. AV")
    name = models.CharField(max_length=120)
    logo = models.ImageField(upload_to="airlines/", blank=True, null=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Aircraft(TimeStampedModel):
    """A specific fleet type, e.g. AEROVA A350."""

    name = models.CharField(max_length=100, unique=True, help_text="e.g. AEROVA A350")
    manufacturer = models.CharField(max_length=100, blank=True)
    model_code = models.CharField(max_length=50, blank=True, help_text="e.g. A350-900")
    range_km = models.PositiveIntegerField(help_text="Maximum range in kilometres")
    cruising_speed_kmh = models.PositiveIntegerField()
    total_passengers = models.PositiveIntegerField()
    first_seats = models.PositiveSmallIntegerField(default=0)
    business_seats = models.PositiveSmallIntegerField(default=0)
    premium_economy_seats = models.PositiveSmallIntegerField(default=0)
    economy_seats = models.PositiveSmallIntegerField(default=0)
    seat_layout = models.CharField(
        max_length=20,
        default="3-3",
        help_text="Economy row layout, e.g. '3-3' or '2-4-2'",
    )
    image = models.ImageField(upload_to="aircraft/", blank=True, null=True)
    image_url = models.URLField(blank=True)
    features = models.JSONField(
        default=list,
        blank=True,
        help_text='List of short feature strings, e.g. ["Lie-flat seats", "Wi-Fi", "Mood lighting"]',
    )

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def display_image(self):
        if self.image:
            return self.image.url
        return self.image_url


CABIN_ECONOMY = "economy"
CABIN_PREMIUM_ECONOMY = "premium_economy"
CABIN_BUSINESS = "business"
CABIN_FIRST = "first"

CABIN_CLASS_CHOICES = [
    (CABIN_ECONOMY, "Economy"),
    (CABIN_PREMIUM_ECONOMY, "Premium Economy"),
    (CABIN_BUSINESS, "Business"),
    (CABIN_FIRST, "First Class"),
]


class Flight(TimeStampedModel):
    """A single, schedulable flight — one origin, one destination, one departure datetime.

    Recurring "routes" are modelled simply by generating multiple Flight rows
    (see `apps.flights.management.commands.seed_data`), which keeps querying
    straightforward for a project of this scope while remaining realistic.
    """

    airline = models.ForeignKey(Airline, related_name="flights", on_delete=models.CASCADE)
    flight_number = models.CharField(max_length=10, help_text="e.g. AV204")
    aircraft = models.ForeignKey(Aircraft, related_name="flights", on_delete=models.PROTECT)

    origin = models.ForeignKey(Airport, related_name="departures", on_delete=models.CASCADE)
    destination = models.ForeignKey(Airport, related_name="arrivals", on_delete=models.CASCADE)

    departure_time = models.DateTimeField()
    arrival_time = models.DateTimeField()

    stops = models.PositiveSmallIntegerField(default=0)
    gate = models.CharField(max_length=10, blank=True)
    terminal = models.CharField(max_length=10, blank=True)

    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["departure_time"]
        indexes = [
            models.Index(fields=["origin", "destination", "departure_time"]),
        ]

    def __str__(self):
        return f"{self.flight_number} {self.origin.code} → {self.destination.code}"

    @property
    def duration(self):
        return self.arrival_time - self.departure_time

    @property
    def duration_display(self):
        total_minutes = int(self.duration.total_seconds() // 60)
        hours, minutes = divmod(total_minutes, 60)
        return f"{hours}h {minutes}m"

    @property
    def stops_display(self):
        return "Non-stop" if self.stops == 0 else f"{self.stops} stop{'s' if self.stops > 1 else ''}"

    def fare_for(self, cabin_class):
        return self.fares.filter(cabin_class=cabin_class).first()

    def cheapest_fare(self):
        return self.fares.order_by("price").first()

    def available_seats_count(self, cabin_class=None):
        qs = self.seats.filter(is_active=True)
        if cabin_class:
            qs = qs.filter(cabin_class=cabin_class)
        occupied_ids = self.seats.filter(
            reservations__status__in=["confirmed", "held"]
        ).values_list("id", flat=True)
        return qs.exclude(id__in=occupied_ids).count()


class Fare(TimeStampedModel):
    """Price + inventory + baggage rules for one cabin class on one flight."""

    flight = models.ForeignKey(Flight, related_name="fares", on_delete=models.CASCADE)
    cabin_class = models.CharField(max_length=20, choices=CABIN_CLASS_CHOICES)
    price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    seats_available = models.PositiveSmallIntegerField(default=0)
    baggage_allowance_kg = models.PositiveSmallIntegerField(default=20)
    cabin_baggage_kg = models.PositiveSmallIntegerField(default=7)
    is_refundable = models.BooleanField(default=False)
    meal_included = models.BooleanField(default=True)
    wifi_available = models.BooleanField(default=True)

    class Meta:
        unique_together = ("flight", "cabin_class")
        ordering = ["price"]

    def __str__(self):
        return f"{self.flight} — {self.get_cabin_class_display()} ({self.price})"


SEAT_AVAILABLE = "available"
SEAT_OCCUPIED = "occupied"

SEAT_TYPE_STANDARD = "standard"
SEAT_TYPE_PREMIUM = "premium"
SEAT_TYPE_EXIT_ROW = "exit_row"

SEAT_TYPE_CHOICES = [
    (SEAT_TYPE_STANDARD, "Standard"),
    (SEAT_TYPE_PREMIUM, "Premium"),
    (SEAT_TYPE_EXIT_ROW, "Emergency Exit"),
]


class Seat(TimeStampedModel):
    """A physical seat on one specific flight's aircraft."""

    flight = models.ForeignKey(Flight, related_name="seats", on_delete=models.CASCADE)
    seat_number = models.CharField(max_length=6, help_text="e.g. 14A")
    row = models.PositiveSmallIntegerField()
    column = models.CharField(max_length=2)
    cabin_class = models.CharField(max_length=20, choices=CABIN_CLASS_CHOICES)
    seat_type = models.CharField(max_length=20, choices=SEAT_TYPE_CHOICES, default=SEAT_TYPE_STANDARD)
    extra_price = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ("flight", "seat_number")
        ordering = ["row", "column"]

    def __str__(self):
        return f"{self.flight.flight_number} · {self.seat_number}"

    def current_status(self):
        active_reservation = self.reservations.filter(status__in=["confirmed", "held"]).first()
        if active_reservation:
            return active_reservation.status
        return SEAT_AVAILABLE
