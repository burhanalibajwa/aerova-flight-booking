from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.bookings.models import STATUS_CONFIRMED, STATUS_PENDING, Booking
from apps.bookings.utils import confirm_booking_seats
from apps.bookings.views import WIZARD_KEY
from apps.notifications.models import Notification, TYPE_PAYMENT_FAILED, TYPE_PAYMENT_SUCCESS
from apps.tickets.services import issue_tickets

from .forms import CheckoutForm
from .models import Payment
from .services import get_gateway


def _get_active_booking(request):
    wizard = request.session.get(WIZARD_KEY, {})
    booking_id = wizard.get("booking_id")
    if not booking_id:
        return None
    return Booking.objects.filter(id=booking_id, user=request.user, status=STATUS_PENDING).first()


@login_required
def checkout(request):
    booking = _get_active_booking(request)
    if not booking:
        messages.error(request, "Your booking session has expired. Please search again.")
        return redirect("flights:search")

    if request.method == "POST":
        form = CheckoutForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            gateway = get_gateway()

            if data["method"] == "card":
                result = gateway.charge(
                    amount=booking.total,
                    currency=booking.currency,
                    card_number=data["card_number"],
                    cvv=data["cvv"],
                    cardholder_name=data["cardholder_name"],
                )
            else:
                # Bank transfer / wallet / pay-later are treated as instantly
                # "successful" mock confirmations for this demonstration project.
                from .services import PaymentResult
                import uuid

                result = PaymentResult(success=True, transaction_reference="TXN-" + uuid.uuid4().hex[:12].upper())

            payment = Payment.objects.create(
                booking=booking,
                method=data["method"],
                status="success" if result.success else "failed",
                amount=booking.total,
                currency=booking.currency,
                transaction_reference=result.transaction_reference,
                cardholder_name=data.get("cardholder_name", ""),
                card_brand=result.card_brand,
                card_last4=result.card_last4,
                billing_address=data.get("billing_address", ""),
                billing_city=data.get("billing_city", ""),
                billing_country=data.get("billing_country", ""),
                failure_reason=result.failure_reason,
                paid_at=timezone.now() if result.success else None,
            )

            if result.success:
                booking.status = STATUS_CONFIRMED
                booking.save(update_fields=["status", "updated_at"])
                confirm_booking_seats(booking)
                issue_tickets(booking)
                Notification.objects.create(
                    user=request.user,
                    notification_type=TYPE_PAYMENT_SUCCESS,
                    title="Payment Successful",
                    message=f"Your payment of {booking.currency} {booking.total} for booking {booking.pnr} was successful.",
                    booking=booking,
                )
                return redirect("bookings:confirmation", pnr=booking.pnr)
            else:
                Notification.objects.create(
                    user=request.user,
                    notification_type=TYPE_PAYMENT_FAILED,
                    title="Payment Failed",
                    message=result.failure_reason or "Your payment could not be processed.",
                    booking=booking,
                )
                messages.error(request, result.failure_reason or "Payment failed. Please try again.")
    else:
        form = CheckoutForm()

    return render(
        request,
        "payments/checkout.html",
        {
            "booking": booking,
            "form": form,
            "legs": booking.all_legs,
            "passengers": booking.passengers.all(),
        },
    )
