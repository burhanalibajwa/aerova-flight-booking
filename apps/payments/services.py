"""A clean, swappable mock payment gateway.

This module exists so the rest of the codebase never talks to card data
directly — it calls `MockPaymentGateway.charge(...)` and gets back a
`PaymentResult`. Swapping in a real processor (Stripe, Adyen, a local PSP)
later means writing one new class with the same `charge()` signature and
pointing `get_gateway()` at it — nothing else in the project needs to change.
"""

import random
import string
import uuid
from dataclasses import dataclass

from django.conf import settings


@dataclass
class PaymentResult:
    success: bool
    transaction_reference: str
    card_brand: str = ""
    card_last4: str = ""
    failure_reason: str = ""


def _detect_brand(card_number):
    digits = card_number.replace(" ", "")
    if digits.startswith("4"):
        return "Visa"
    if digits.startswith(("51", "52", "53", "54", "55")):
        return "Mastercard"
    if digits.startswith(("34", "37")):
        return "American Express"
    return "Card"


class MockPaymentGateway:
    """Simulates an external payment processor's card-charge API.

    SECURITY: the raw card number and CVV are used only in-memory, for this
    single function call, to derive a brand + masked last-4 — they are never
    written to the database, logged, or returned to the caller.
    """

    def charge(self, *, amount, currency, card_number, cvv, cardholder_name):
        digits = "".join(ch for ch in card_number if ch.isdigit())
        reference = "TXN-" + uuid.uuid4().hex[:12].upper()

        if not getattr(settings, "MOCK_PAYMENT_ALWAYS_SUCCEED", True):
            # Small deterministic failure chance for demoing the failure state.
            if digits.endswith("0000"):
                return PaymentResult(
                    success=False,
                    transaction_reference=reference,
                    failure_reason="The bank declined this card. Please try another payment method.",
                )

        if digits.endswith("0000") and len(digits) >= 4:
            # Reserved test number that always fails, regardless of the global flag,
            # so the failure UI can always be demonstrated on request.
            return PaymentResult(
                success=False,
                transaction_reference=reference,
                failure_reason="The bank declined this card. Please try another payment method.",
            )

        return PaymentResult(
            success=True,
            transaction_reference=reference,
            card_brand=_detect_brand(digits),
            card_last4=digits[-4:] if len(digits) >= 4 else "0000",
        )


def get_gateway():
    return MockPaymentGateway()
