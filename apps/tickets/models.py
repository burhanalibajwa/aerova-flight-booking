import random
import string

from django.db import models

from apps.core.models import TimeStampedModel


def generate_ticket_number():
    """Mimics a real IATA e-ticket number: 3-digit airline prefix + 10 digits."""
    return "070" + "".join(random.choices(string.digits, k=10))


class Ticket(TimeStampedModel):
    """The digital e-ticket for one passenger, covering every flight leg in the booking."""

    booking = models.ForeignKey("bookings.Booking", related_name="tickets", on_delete=models.CASCADE)
    passenger = models.ForeignKey("bookings.Passenger", related_name="tickets", on_delete=models.CASCADE)
    ticket_number = models.CharField(max_length=20, unique=True, default=generate_ticket_number)
    issued_at = models.DateTimeField(auto_now_add=True)
    pdf_file = models.FileField(upload_to="tickets/", blank=True, null=True)

    class Meta:
        ordering = ["-issued_at"]

    def __str__(self):
        return f"{self.ticket_number} — {self.passenger}"


BOARDING_GROUP_CHOICES = [
    ("1", "Group 1 — Priority"),
    ("2", "Group 2"),
    ("3", "Group 3"),
    ("4", "Group 4"),
]


class BoardingPass(TimeStampedModel):
    """Generated at online check-in for one passenger on one specific flight leg."""

    ticket = models.ForeignKey(Ticket, related_name="boarding_passes", on_delete=models.CASCADE)
    booking_flight = models.ForeignKey(
        "bookings.BookingFlight", related_name="boarding_passes", on_delete=models.CASCADE
    )
    seat = models.ForeignKey("flights.Seat", related_name="boarding_passes", on_delete=models.SET_NULL, null=True)
    boarding_group = models.CharField(max_length=1, choices=BOARDING_GROUP_CHOICES, default="3")
    boarding_time = models.DateTimeField(blank=True, null=True)
    barcode_data = models.CharField(max_length=255, blank=True)
    is_checked_in = models.BooleanField(default=False)
    checked_in_at = models.DateTimeField(blank=True, null=True)
    pdf_file = models.FileField(upload_to="boarding_passes/", blank=True, null=True)

    class Meta:
        unique_together = ("ticket", "booking_flight")

    def __str__(self):
        return f"Boarding pass — {self.ticket.passenger} — {self.booking_flight.flight.flight_number}"
