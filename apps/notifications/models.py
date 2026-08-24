from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel

TYPE_BOOKING_CONFIRMED = "booking_confirmed"
TYPE_PAYMENT_SUCCESS = "payment_success"
TYPE_PAYMENT_FAILED = "payment_failed"
TYPE_CHECKIN_OPEN = "checkin_open"
TYPE_FLIGHT_UPDATE = "flight_update"
TYPE_PROMOTION = "promotion"

NOTIFICATION_TYPE_CHOICES = [
    (TYPE_BOOKING_CONFIRMED, "Booking Confirmed"),
    (TYPE_PAYMENT_SUCCESS, "Payment Successful"),
    (TYPE_PAYMENT_FAILED, "Payment Failed"),
    (TYPE_CHECKIN_OPEN, "Check-in Available"),
    (TYPE_FLIGHT_UPDATE, "Flight Update"),
    (TYPE_PROMOTION, "Promotion"),
]


class Notification(TimeStampedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="notifications", on_delete=models.CASCADE)
    notification_type = models.CharField(max_length=30, choices=NOTIFICATION_TYPE_CHOICES)
    title = models.CharField(max_length=150)
    message = models.CharField(max_length=255)
    booking = models.ForeignKey(
        "bookings.Booking", related_name="notifications", on_delete=models.CASCADE, blank=True, null=True
    )
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} → {self.user}"
