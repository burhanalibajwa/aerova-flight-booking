from django.db import models

from apps.core.models import TimeStampedModel

METHOD_CARD = "card"
METHOD_BANK_TRANSFER = "bank_transfer"
METHOD_WALLET = "wallet"
METHOD_CASH = "cash"

PAYMENT_METHOD_CHOICES = [
    (METHOD_CARD, "Credit / Debit Card"),
    (METHOD_BANK_TRANSFER, "Bank Transfer"),
    (METHOD_WALLET, "Wallet"),
    (METHOD_CASH, "Pay Later / Cash at Counter"),
]

PAY_PENDING = "pending"
PAY_SUCCESS = "success"
PAY_FAILED = "failed"
PAY_REFUNDED = "refunded"

PAYMENT_STATUS_CHOICES = [
    (PAY_PENDING, "Pending"),
    (PAY_SUCCESS, "Success"),
    (PAY_FAILED, "Failed"),
    (PAY_REFUNDED, "Refunded"),
]


class Payment(TimeStampedModel):
    """A single payment attempt against a booking.

    SECURITY NOTE: this is a mock gateway for demonstration purposes only.
    We NEVER persist a full card number or CVV — only a masked last-4 and
    the card brand, exactly as a real integration (Stripe/Adyen/etc.) would
    hand back to us after tokenising the card on their end.
    """

    booking = models.ForeignKey("bookings.Booking", related_name="payments", on_delete=models.CASCADE)
    method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, default=METHOD_CARD)
    status = models.CharField(max_length=15, choices=PAYMENT_STATUS_CHOICES, default=PAY_PENDING)

    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default="PKR")

    transaction_reference = models.CharField(max_length=40, unique=True)
    cardholder_name = models.CharField(max_length=120, blank=True)
    card_brand = models.CharField(max_length=20, blank=True)
    card_last4 = models.CharField(max_length=4, blank=True)

    billing_address = models.CharField(max_length=255, blank=True)
    billing_city = models.CharField(max_length=100, blank=True)
    billing_country = models.CharField(max_length=100, blank=True)

    failure_reason = models.CharField(max_length=255, blank=True)
    paid_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.transaction_reference} — {self.status}"
