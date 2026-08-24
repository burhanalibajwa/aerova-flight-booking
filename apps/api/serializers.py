from rest_framework import serializers

from apps.bookings.models import (
    AddOn,
    Booking,
    BookingAddOn,
    BookingFlight,
    Passenger,
    SeatReservation,
)
from apps.destinations.models import Destination
from apps.flights.models import Aircraft, Airline, Airport, Fare, Flight, Seat
from apps.payments.models import Payment
from apps.tickets.models import BoardingPass, Ticket


class AirportSerializer(serializers.ModelSerializer):
    class Meta:
        model = Airport
        fields = ["id", "code", "name", "city", "country", "timezone"]


class AirlineSerializer(serializers.ModelSerializer):
    class Meta:
        model = Airline
        fields = ["id", "code", "name"]


class AircraftSerializer(serializers.ModelSerializer):
    class Meta:
        model = Aircraft
        fields = [
            "id", "name", "manufacturer", "model_code", "range_km", "cruising_speed_kmh",
            "total_passengers", "seat_layout", "features", "display_image",
        ]


class FareSerializer(serializers.ModelSerializer):
    cabin_class_display = serializers.CharField(source="get_cabin_class_display", read_only=True)

    class Meta:
        model = Fare
        fields = [
            "id", "cabin_class", "cabin_class_display", "price", "seats_available",
            "baggage_allowance_kg", "cabin_baggage_kg", "is_refundable", "meal_included", "wifi_available",
        ]


class FlightSerializer(serializers.ModelSerializer):
    airline = AirlineSerializer(read_only=True)
    aircraft = AircraftSerializer(read_only=True)
    origin = AirportSerializer(read_only=True)
    destination = AirportSerializer(read_only=True)
    fares = FareSerializer(many=True, read_only=True)
    duration_display = serializers.CharField(read_only=True)
    stops_display = serializers.CharField(read_only=True)

    class Meta:
        model = Flight
        fields = [
            "id", "flight_number", "airline", "aircraft", "origin", "destination",
            "departure_time", "arrival_time", "duration_display", "stops", "stops_display",
            "gate", "terminal", "fares",
        ]


class FlightSearchQuerySerializer(serializers.Serializer):
    origin = serializers.CharField()
    destination = serializers.CharField()
    departure_date = serializers.DateField()
    cabin_class = serializers.ChoiceField(
        choices=["economy", "premium_economy", "business", "first"], default="economy"
    )
    sort = serializers.ChoiceField(
        choices=["best", "cheapest", "fastest", "departure", "arrival"], default="best", required=False
    )


class DestinationSerializer(serializers.ModelSerializer):
    airport = AirportSerializer(read_only=True)

    class Meta:
        model = Destination
        fields = [
            "id", "name", "slug", "tagline", "description", "hero_image_url",
            "gallery_image_urls", "best_time_to_visit", "popular_attractions",
            "starting_price", "airport",
        ]


class SeatSerializer(serializers.ModelSerializer):
    status = serializers.SerializerMethodField()

    class Meta:
        model = Seat
        fields = ["id", "seat_number", "row", "column", "cabin_class", "seat_type", "extra_price", "status"]

    def get_status(self, obj):
        return obj.current_status()


class PassengerSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)
    passenger_type_display = serializers.CharField(source="get_passenger_type_display", read_only=True)

    class Meta:
        model = Passenger
        fields = [
            "id", "passenger_type", "passenger_type_display", "first_name", "last_name",
            "full_name", "date_of_birth", "gender", "nationality", "passport_number", "passport_expiry",
            "email", "phone",
        ]


class PassengerWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Passenger
        fields = [
            "passenger_type", "first_name", "last_name", "date_of_birth", "gender",
            "nationality", "passport_number", "passport_expiry", "email", "phone",
            "emergency_contact_name", "emergency_contact_phone",
        ]


class BookingFlightSerializer(serializers.ModelSerializer):
    flight = FlightSerializer(read_only=True)
    cabin_class_display = serializers.CharField(source="get_cabin_class_display", read_only=True)

    class Meta:
        model = BookingFlight
        fields = ["id", "flight", "cabin_class", "cabin_class_display", "leg_order"]


class SeatReservationSerializer(serializers.ModelSerializer):
    seat = SeatSerializer(read_only=True)

    class Meta:
        model = SeatReservation
        fields = ["id", "passenger", "flight", "seat", "status", "held_until"]


class AddOnSerializer(serializers.ModelSerializer):
    category_display = serializers.CharField(source="get_category_display", read_only=True)

    class Meta:
        model = AddOn
        fields = ["id", "category", "category_display", "name", "description", "icon", "image_url", "price"]


class BookingAddOnSerializer(serializers.ModelSerializer):
    addon = AddOnSerializer(read_only=True)
    subtotal = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = BookingAddOn
        fields = ["id", "addon", "passenger", "flight", "quantity", "unit_price", "subtotal"]


class BookingSerializer(serializers.ModelSerializer):
    booking_flights = BookingFlightSerializer(many=True, read_only=True)
    passengers = PassengerSerializer(many=True, read_only=True)
    seat_reservations = SeatReservationSerializer(many=True, read_only=True)
    addons = BookingAddOnSerializer(many=True, read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    trip_type_display = serializers.CharField(source="get_trip_type_display", read_only=True)

    class Meta:
        model = Booking
        fields = [
            "id", "pnr", "status", "status_display", "trip_type", "trip_type_display",
            "contact_email", "contact_phone", "adults", "children", "infants",
            "subtotal", "addons_total", "taxes", "total", "currency",
            "booking_flights", "passengers", "seat_reservations", "addons",
            "created_at", "checked_in_at", "cancelled_at",
        ]
        read_only_fields = fields


class BookingCreateSerializer(serializers.Serializer):
    """Payload for POST /api/bookings/ — creates a booking from an already-selected itinerary."""

    trip_type = serializers.ChoiceField(choices=["one_way", "round_trip", "multi_city"])
    contact_email = serializers.EmailField()
    contact_phone = serializers.CharField(max_length=30)
    flight_legs = serializers.ListField(
        child=serializers.DictField(), help_text="[{'flight_id': 1, 'cabin_class': 'economy'}, ...]"
    )
    passengers = PassengerWriteSerializer(many=True)

    def create(self, validated_data):
        from apps.bookings.models import BookingFlight, Passenger
        from apps.bookings.utils import generate_pnr

        request = self.context["request"]
        adults = sum(1 for p in validated_data["passengers"] if p["passenger_type"] == "adult")
        children = sum(1 for p in validated_data["passengers"] if p["passenger_type"] == "child")
        infants = sum(1 for p in validated_data["passengers"] if p["passenger_type"] == "infant")

        booking = Booking.objects.create(
            user=request.user,
            pnr=generate_pnr(),
            trip_type=validated_data["trip_type"],
            contact_email=validated_data["contact_email"],
            contact_phone=validated_data["contact_phone"],
            adults=adults or 1,
            children=children,
            infants=infants,
        )
        for order, leg in enumerate(validated_data["flight_legs"]):
            BookingFlight.objects.create(
                booking=booking, flight_id=leg["flight_id"], cabin_class=leg["cabin_class"], leg_order=order
            )
        for p in validated_data["passengers"]:
            Passenger.objects.create(booking=booking, **p)

        booking.recalculate_totals()
        return booking


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = [
            "id", "booking", "method", "status", "amount", "currency",
            "transaction_reference", "card_brand", "card_last4", "paid_at", "created_at",
        ]
        read_only_fields = fields


class PaymentCreateSerializer(serializers.Serializer):
    booking_pnr = serializers.CharField()
    method = serializers.ChoiceField(choices=["card", "bank_transfer", "wallet", "cash"])
    cardholder_name = serializers.CharField(required=False, allow_blank=True)
    card_number = serializers.CharField(required=False, allow_blank=True)
    cvv = serializers.CharField(required=False, allow_blank=True)
    billing_address = serializers.CharField(required=False, allow_blank=True)
    billing_city = serializers.CharField(required=False, allow_blank=True)
    billing_country = serializers.CharField(required=False, allow_blank=True)


class TicketSerializer(serializers.ModelSerializer):
    passenger = PassengerSerializer(read_only=True)

    class Meta:
        model = Ticket
        fields = ["id", "ticket_number", "passenger", "issued_at", "pdf_file"]


class BoardingPassSerializer(serializers.ModelSerializer):
    seat = SeatSerializer(read_only=True)

    class Meta:
        model = BoardingPass
        fields = [
            "id", "ticket", "booking_flight", "seat", "boarding_group",
            "boarding_time", "is_checked_in", "checked_in_at", "pdf_file",
        ]


class CheckInSerializer(serializers.Serializer):
    pnr = serializers.CharField()
    last_name = serializers.CharField()
    booking_flight_id = serializers.IntegerField()
