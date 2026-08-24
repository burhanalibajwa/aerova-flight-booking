from datetime import timedelta

from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.bookings.models import STATUS_CANCELLED, STATUS_CONFIRMED, STATUS_PENDING, Booking
from apps.bookings.utils import confirm_booking_seats
from apps.destinations.models import Destination
from apps.flights.models import Airport, Flight
from apps.flights.utils import search_flights
from apps.notifications.models import Notification, TYPE_BOOKING_CONFIRMED, TYPE_PAYMENT_SUCCESS
from apps.payments.models import Payment
from apps.payments.services import get_gateway
from apps.tickets.models import Ticket
from apps.tickets.services import issue_boarding_passes, issue_tickets

from .serializers import (
    BookingCreateSerializer,
    BookingSerializer,
    CheckInSerializer,
    DestinationSerializer,
    FlightSearchQuerySerializer,
    FlightSerializer,
    PaymentCreateSerializer,
    PaymentSerializer,
    TicketSerializer,
)


class FlightViewSet(viewsets.ReadOnlyModelViewSet):
    """GET /api/flights/  and  GET /api/flights/<id>/"""

    queryset = Flight.objects.filter(is_active=True).select_related(
        "airline", "aircraft", "origin", "destination"
    ).prefetch_related("fares")
    serializer_class = FlightSerializer
    permission_classes = [permissions.AllowAny]
    throttle_scope = "flight-search"

    @action(detail=False, methods=["post"], url_path="search")
    def search(self, request):
        """POST /api/flights/search/ — structured flight search."""
        query = FlightSearchQuerySerializer(data=request.data)
        query.is_valid(raise_exception=True)
        data = query.validated_data

        origin = get_object_or_404(Airport, code=data["origin"].upper())
        destination = get_object_or_404(Airport, code=data["destination"].upper())

        flights = search_flights(
            origin=origin,
            destination=destination,
            departure_date=data["departure_date"],
            cabin_class=data["cabin_class"],
            request_params={"sort": data.get("sort", "best")},
        )
        serializer = FlightSerializer(flights, many=True)
        return Response({"count": len(flights), "results": serializer.data})


class DestinationViewSet(viewsets.ReadOnlyModelViewSet):
    """GET /api/destinations/  and  GET /api/destinations/<slug>/"""

    queryset = Destination.objects.select_related("airport").all()
    serializer_class = DestinationSerializer
    permission_classes = [permissions.AllowAny]
    lookup_field = "slug"


class BookingViewSet(viewsets.ModelViewSet):
    """
    GET  /api/bookings/         — the authenticated user's bookings
    POST /api/bookings/         — create a booking from a selected itinerary
    GET  /api/bookings/<id>/    — booking detail
    POST /api/bookings/<id>/cancel/
    """

    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        return (
            Booking.objects.filter(user=self.request.user)
            .prefetch_related("booking_flights__flight", "passengers", "seat_reservations", "addons")
            .order_by("-created_at")
        )

    def create(self, request, *args, **kwargs):
        serializer = BookingCreateSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        booking = serializer.save()
        return Response(BookingSerializer(booking).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        booking = self.get_object()
        if booking.status == STATUS_CANCELLED:
            return Response({"detail": "Booking already cancelled."}, status=status.HTTP_400_BAD_REQUEST)
        booking.status = STATUS_CANCELLED
        booking.cancelled_at = timezone.now()
        booking.save(update_fields=["status", "cancelled_at", "updated_at"])
        booking.seat_reservations.update(status="cancelled")
        return Response(BookingSerializer(booking).data)


class TicketDetailAPIView(APIView):
    """GET /api/tickets/<id>/"""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        ticket = get_object_or_404(Ticket, pk=pk, booking__user=request.user)
        return Response(TicketSerializer(ticket).data)


class PaymentAPIView(APIView):
    """POST /api/payment/ — charges the mock gateway and confirms the booking on success."""

    permission_classes = [permissions.IsAuthenticated]
    throttle_scope = "payment"

    def post(self, request):
        serializer = PaymentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        booking = get_object_or_404(
            Booking, pnr=data["booking_pnr"].upper(), user=request.user, status=STATUS_PENDING
        )

        gateway = get_gateway()
        if data["method"] == "card":
            result = gateway.charge(
                amount=booking.total,
                currency=booking.currency,
                card_number=data.get("card_number", ""),
                cvv=data.get("cvv", ""),
                cardholder_name=data.get("cardholder_name", ""),
            )
        else:
            import uuid

            from apps.payments.services import PaymentResult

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
                message=f"Payment for booking {booking.pnr} was successful.",
                booking=booking,
            )
            return Response(PaymentSerializer(payment).data, status=status.HTTP_201_CREATED)

        return Response(PaymentSerializer(payment).data, status=status.HTTP_402_PAYMENT_REQUIRED)


class CheckInAPIView(APIView):
    """POST /api/check-in/"""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = CheckInSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        booking = get_object_or_404(
            Booking,
            pnr=data["pnr"].upper(),
            passengers__last_name__iexact=data["last_name"],
            status=STATUS_CONFIRMED,
        )
        booking_flight = get_object_or_404(booking.booking_flights, pk=data["booking_flight_id"])

        from django.conf import settings

        now = timezone.now()
        opens = booking_flight.flight.departure_time - timedelta(hours=settings.CHECKIN_OPENS_HOURS_BEFORE)
        closes = booking_flight.flight.departure_time - timedelta(hours=settings.CHECKIN_CLOSES_HOURS_BEFORE)
        if not (opens <= now <= closes):
            return Response({"detail": "Check-in is not currently open for this flight."}, status=400)

        passes = issue_boarding_passes(booking=booking, booking_flight=booking_flight)
        from .serializers import BoardingPassSerializer

        return Response(BoardingPassSerializer(passes, many=True).data, status=status.HTTP_201_CREATED)
