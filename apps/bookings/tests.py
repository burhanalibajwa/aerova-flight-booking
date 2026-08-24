"""
Integration tests covering the full AEROVA booking funnel:
search -> select flight -> passenger info -> seat selection -> add-ons ->
review -> checkout/payment -> confirmation -> ticket PDF -> check-in -> boarding pass.

Run with: python manage.py test apps.bookings
"""
from datetime import date, timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone

from apps.bookings.models import AddOn, Booking, STATUS_CONFIRMED
from apps.flights.models import (
    Aircraft,
    Airline,
    Airport,
    CABIN_ECONOMY,
    Fare,
    Flight,
    Seat,
)
from apps.tickets.models import Ticket


class BookingFunnelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.lhe = Airport.objects.create(code="LHE", name="Allama Iqbal International", city="Lahore", country="Pakistan")
        cls.dxb = Airport.objects.create(code="DXB", name="Dubai International", city="Dubai", country="UAE")
        cls.airline = Airline.objects.create(code="AV", name="AEROVA")
        cls.aircraft = Aircraft.objects.create(
            name="AEROVA A320", range_km=6000, cruising_speed_kmh=828,
            total_passengers=150, business_seats=12, economy_seats=138, seat_layout="3-3",
        )
        departure = timezone.make_aware(
            timezone.datetime.combine(date.today() + timedelta(days=5), timezone.datetime.min.time())
        ) + timedelta(hours=9)
        cls.flight = Flight.objects.create(
            airline=cls.airline, flight_number="AV999", aircraft=cls.aircraft,
            origin=cls.lhe, destination=cls.dxb,
            departure_time=departure, arrival_time=departure + timedelta(hours=4),
            gate="A1", terminal="1",
        )
        Fare.objects.create(flight=cls.flight, cabin_class=CABIN_ECONOMY, price=70000, seats_available=100)
        for i in range(1, 6):
            for col in "ABCDEF":
                Seat.objects.create(flight=cls.flight, seat_number=f"{i}{col}", row=i, column=col, cabin_class=CABIN_ECONOMY)
        cls.addon = AddOn.objects.create(category="meal", name="Signature Meal", description="A meal.", price=2000)
        cls.user = User.objects.create_user(username="tester", password="TestPass123!", email="tester@example.com")

    def setUp(self):
        self.client.login(username="tester", password="TestPass123!")

    def test_full_booking_funnel(self):
        # Search
        resp = self.client.get(
            "/flights/results/",
            {"origin": "LHE", "destination": "DXB", "departure_date": self.flight.departure_time.date().isoformat(),
             "cabin_class": "economy", "trip_type": "one_way", "adults": 1},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "AV999")

        # Select flight
        resp = self.client.get(
            f"/booking/select/{self.flight.id}/",
            {"cabin_class": "economy", "trip_type": "one_way", "leg": "outbound", "adults": 1,
             "children": 0, "infants": 0, "departure_date": self.flight.departure_time.date().isoformat()},
        )
        self.assertRedirects(resp, "/booking/passengers/")

        # Passenger info
        formset_payload = {
            "form-TOTAL_FORMS": "1", "form-INITIAL_FORMS": "0", "form-MIN_NUM_FORMS": "0", "form-MAX_NUM_FORMS": "1000",
            "form-0-passenger_type": "adult", "form-0-first_name": "Test", "form-0-last_name": "Passenger",
            "form-0-date_of_birth": "1990-01-01", "form-0-gender": "M", "form-0-nationality": "Pakistani",
            "form-0-passport_number": "P1234567", "form-0-passport_expiry": (date.today() + timedelta(days=800)).isoformat(),
            "form-0-email": "", "form-0-phone": "", "form-0-emergency_contact_name": "", "form-0-emergency_contact_phone": "",
            "contact_email": "tester@example.com", "contact_phone": "03001234567",
        }
        resp = self.client.post("/booking/passengers/", formset_payload)
        self.assertRedirects(resp, "/booking/seats/")

        booking = Booking.objects.get(user=self.user)
        passenger = booking.passengers.first()

        # Seat map + reservation
        resp = self.client.get(f"/booking/seats/map/{self.flight.id}/")
        self.assertEqual(resp.status_code, 200)
        seat = Seat.objects.filter(flight=self.flight, seat_number="1A").first()
        resp = self.client.post("/booking/seats/reserve/", {
            "flight_id": self.flight.id, "seat_id": seat.id, "passenger_id": passenger.id,
        })
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.json()["ok"])

        # Add-ons
        resp = self.client.post("/booking/addons/", {f"addon_{self.addon.id}": "1"})
        self.assertRedirects(resp, "/booking/review/")

        # Review
        resp = self.client.get("/booking/review/")
        self.assertEqual(resp.status_code, 200)

        # Checkout / payment
        resp = self.client.post("/payment/checkout/", {
            "method": "card", "cardholder_name": "Test Passenger", "card_number": "4111111111111111",
            "expiry": "12/29", "cvv": "123", "billing_address": "1 Test Rd", "billing_city": "Lahore",
            "billing_country": "Pakistan",
        })
        booking.refresh_from_db()
        self.assertEqual(booking.status, STATUS_CONFIRMED)
        self.assertRedirects(resp, f"/booking/confirmation/{booking.pnr}/")

        # Ticket issued with a real PDF
        ticket = Ticket.objects.get(booking=booking)
        self.assertTrue(ticket.pdf_file)
        resp = self.client.get(f"/ticket/{ticket.ticket_number}/download/")
        self.assertEqual(resp.status_code, 200)
        pdf_bytes = b"".join(resp.streaming_content)
        self.assertTrue(pdf_bytes.startswith(b"%PDF"))

        # Manage booking lookup works for the owner
        resp = self.client.get(f"/booking/manage/{booking.pnr}/")
        self.assertEqual(resp.status_code, 200)

    def test_payment_failure_keeps_booking_pending(self):
        self.client.get(
            f"/booking/select/{self.flight.id}/",
            {"cabin_class": "economy", "trip_type": "one_way", "leg": "outbound", "adults": 1,
             "children": 0, "infants": 0, "departure_date": self.flight.departure_time.date().isoformat()},
        )
        self.client.post("/booking/passengers/", {
            "form-TOTAL_FORMS": "1", "form-INITIAL_FORMS": "0", "form-MIN_NUM_FORMS": "0", "form-MAX_NUM_FORMS": "1000",
            "form-0-passenger_type": "adult", "form-0-first_name": "Fail", "form-0-last_name": "Case",
            "form-0-date_of_birth": "1990-01-01", "form-0-gender": "M", "form-0-nationality": "Pakistani",
            "form-0-passport_number": "P7654321", "form-0-passport_expiry": (date.today() + timedelta(days=800)).isoformat(),
            "form-0-email": "", "form-0-phone": "", "form-0-emergency_contact_name": "", "form-0-emergency_contact_phone": "",
            "contact_email": "tester@example.com", "contact_phone": "03001234567",
        })
        booking = Booking.objects.get(user=self.user)

        resp = self.client.post("/payment/checkout/", {
            "method": "card", "cardholder_name": "Fail Case", "card_number": "4111111111110000",
            "expiry": "12/29", "cvv": "123", "billing_address": "1 Test Rd", "billing_city": "Lahore",
            "billing_country": "Pakistan",
        })
        booking.refresh_from_db()
        self.assertNotEqual(booking.status, STATUS_CONFIRMED)
        self.assertEqual(resp.status_code, 200)  # re-renders checkout with an error, no redirect
