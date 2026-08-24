"""PDF generation for e-tickets and boarding passes.

Uses ReportLab for layout/drawing and `qrcode` to embed a scannable QR code
on each document. No external network calls are made — everything is
rendered locally and saved into MEDIA_ROOT via Django's FileField.
"""

import io
from datetime import timedelta

import qrcode
from django.core.files.base import ContentFile
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

NAVY = colors.HexColor("#0A1628")
MIDNIGHT = colors.HexColor("#0F1F3D")
GOLD = colors.HexColor("#C9A961")
SILVER = colors.HexColor("#C7CDD6")
WHITE = colors.white


def _qr_image(data):
    qr = qrcode.QRCode(border=1, box_size=8)
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0A1628", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return ImageReader(buf)


def _draw_barcode(c, x, y, width, height, seed):
    """A stylised pseudo-barcode (varying-width bars) purely for visual flavour."""
    import random

    rng = random.Random(seed)
    cursor = x
    c.setFillColor(NAVY)
    while cursor < x + width:
        bar_w = rng.choice([0.6, 1.0, 1.6, 2.2]) * mm
        if rng.random() > 0.35:
            c.rect(cursor, y, bar_w, height, fill=1, stroke=0)
        cursor += bar_w + 0.6 * mm


def _header(c, page_width, top, title):
    c.setFillColor(NAVY)
    c.rect(0, top - 26 * mm, page_width, 26 * mm, fill=1, stroke=0)
    c.setFillColor(WHITE)
    c.setFont("Helvetica-Bold", 20)
    c.drawString(14 * mm, top - 12 * mm, "AEROVA")
    c.setFont("Helvetica", 8)
    c.setFillColor(SILVER)
    c.drawString(14 * mm, top - 18 * mm, "Your Journey Begins Above the Clouds.")
    c.setFont("Helvetica-Bold", 12)
    c.setFillColor(GOLD)
    c.drawRightString(page_width - 14 * mm, top - 15 * mm, title)


def generate_ticket_pdf(ticket):
    booking = ticket.booking
    passenger = ticket.passenger
    legs = list(booking.all_legs)

    buf = io.BytesIO()
    page_w, page_h = letter
    c = canvas.Canvas(buf, pagesize=letter)

    _header(c, page_w, page_h, "E-TICKET / ITINERARY RECEIPT")

    y = page_h - 40 * mm
    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(14 * mm, y, f"PASSENGER: {passenger.full_name.upper()}")
    c.setFont("Helvetica", 9)
    c.setFillColor(colors.HexColor("#333333"))
    c.drawString(14 * mm, y - 6 * mm, f"Booking Reference (PNR): {booking.pnr}")
    c.drawString(14 * mm, y - 11 * mm, f"E-Ticket Number: {ticket.ticket_number}")
    c.drawString(14 * mm, y - 16 * mm, f"Passenger Type: {passenger.get_passenger_type_display()}")

    qr_img = _qr_image(f"AEROVA|{booking.pnr}|{ticket.ticket_number}")
    c.drawImage(qr_img, page_w - 45 * mm, y - 20 * mm, width=30 * mm, height=30 * mm)

    y -= 30 * mm
    for leg in legs:
        flight = leg.flight
        seat_res = booking.seat_reservations.filter(
            passenger=passenger, flight=flight, status="confirmed"
        ).first()

        c.setFillColor(MIDNIGHT)
        c.rect(14 * mm, y - 38 * mm, page_w - 28 * mm, 34 * mm, fill=0, stroke=1)

        c.setFont("Helvetica-Bold", 10)
        c.setFillColor(NAVY)
        c.drawString(18 * mm, y - 8 * mm, f"{flight.airline.name}  ·  Flight {flight.flight_number}")

        c.setFont("Helvetica-Bold", 16)
        c.drawString(18 * mm, y - 18 * mm, flight.origin.code)
        c.setFont("Helvetica", 8)
        c.drawString(18 * mm, y - 23 * mm, flight.origin.city)
        c.drawString(18 * mm, y - 28 * mm, flight.departure_time.strftime("%d %b %Y, %H:%M"))

        c.setFont("Helvetica", 9)
        c.setFillColor(GOLD)
        c.drawCentredString(page_w / 2, y - 20 * mm, "✈  " + flight.duration_display + "  ·  " + flight.stops_display)

        c.setFont("Helvetica-Bold", 16)
        c.setFillColor(NAVY)
        c.drawRightString(page_w - 18 * mm, y - 18 * mm, flight.destination.code)
        c.setFont("Helvetica", 8)
        c.drawRightString(page_w - 18 * mm, y - 23 * mm, flight.destination.city)
        c.drawRightString(page_w - 18 * mm, y - 28 * mm, flight.arrival_time.strftime("%d %b %Y, %H:%M"))

        c.setFont("Helvetica", 8)
        c.setFillColor(colors.HexColor("#555555"))
        seat_label = seat_res.seat.seat_number if seat_res else "Not yet assigned"
        c.drawString(
            18 * mm,
            y - 34 * mm,
            f"Aircraft: {flight.aircraft.name}   ·   Cabin: {leg.get_cabin_class_display()}   ·   Seat: {seat_label}"
            f"   ·   Terminal: {flight.terminal or '—'}   ·   Gate: {flight.gate or 'TBA'}",
        )
        y -= 42 * mm

    c.setFont("Helvetica-Oblique", 7)
    c.setFillColor(colors.HexColor("#888888"))
    c.drawString(
        14 * mm,
        20 * mm,
        "This is an electronic itinerary receipt, not a boarding pass. Complete online check-in to receive your boarding pass.",
    )
    c.drawString(14 * mm, 15 * mm, "Cancellation & refund policy applies as per fare conditions selected at booking.")

    c.showPage()
    c.save()
    buf.seek(0)
    return buf


def generate_boarding_pass_pdf(boarding_pass):
    ticket = boarding_pass.ticket
    booking = ticket.booking
    passenger = ticket.passenger
    flight = boarding_pass.booking_flight.flight

    buf = io.BytesIO()
    page_w, page_h = (210 * mm, 95 * mm)  # wide boarding-pass card format
    c = canvas.Canvas(buf, pagesize=(page_w, page_h))

    c.setFillColor(NAVY)
    c.rect(0, 0, page_w, page_h, fill=1, stroke=0)

    # Main stub
    stub_w = page_w * 0.72
    c.setFillColor(WHITE)
    c.rect(4 * mm, 4 * mm, stub_w - 8 * mm, page_h - 8 * mm, fill=1, stroke=0)

    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(10 * mm, page_h - 14 * mm, "AEROVA")
    c.setFont("Helvetica", 7)
    c.setFillColor(colors.HexColor("#666666"))
    c.drawString(10 * mm, page_h - 19 * mm, "BOARDING PASS")

    c.setFont("Helvetica-Bold", 11)
    c.setFillColor(NAVY)
    c.drawString(10 * mm, page_h - 30 * mm, passenger.full_name.upper())

    col2 = 55 * mm
    labels = [
        ("FROM", flight.origin.code, flight.origin.city),
        ("TO", flight.destination.code, flight.destination.city),
    ]
    x = 10 * mm
    for label, code, city in labels:
        c.setFont("Helvetica", 6)
        c.setFillColor(colors.HexColor("#888888"))
        c.drawString(x, page_h - 40 * mm, label)
        c.setFont("Helvetica-Bold", 14)
        c.setFillColor(NAVY)
        c.drawString(x, page_h - 47 * mm, code)
        c.setFont("Helvetica", 6)
        c.drawString(x, page_h - 51 * mm, city)
        x += col2

    details = [
        ("FLIGHT", flight.flight_number),
        ("DATE", flight.departure_time.strftime("%d %b %Y")),
        ("BOARDING", (flight.departure_time - timedelta(minutes=40)).strftime("%H:%M")),
        ("GATE", flight.gate or "TBA"),
        ("SEAT", boarding_pass.seat.seat_number if boarding_pass.seat else "—"),
        ("GROUP", boarding_pass.get_boarding_group_display()),
    ]
    x = 10 * mm
    col_w = (stub_w - 20 * mm) / 3
    for i, (label, value) in enumerate(details):
        cx = 10 * mm + (i % 3) * col_w
        cy = page_h - 62 * mm - (i // 3) * 14 * mm
        c.setFont("Helvetica", 6)
        c.setFillColor(colors.HexColor("#888888"))
        c.drawString(cx, cy, label)
        c.setFont("Helvetica-Bold", 10)
        c.setFillColor(NAVY)
        c.drawString(cx, cy - 6, value)

    _draw_barcode(c, 10 * mm, 4 * mm, stub_w - 20 * mm, 6 * mm, seed=boarding_pass.barcode_data or ticket.ticket_number)

    # Tear-off perforation
    c.setDash(2, 2)
    c.setStrokeColor(colors.HexColor("#999999"))
    c.line(stub_w, 2 * mm, stub_w, page_h - 2 * mm)
    c.setDash()

    # Small stub on the right
    c.setFillColor(colors.HexColor("#0F1F3D"))
    c.setFont("Helvetica-Bold", 10)
    c.setFillColor(WHITE)
    c.drawCentredString(stub_w + (page_w - stub_w) / 2, page_h - 14 * mm, "AEROVA")
    c.setFont("Helvetica-Bold", 12)
    c.drawCentredString(stub_w + (page_w - stub_w) / 2, page_h - 24 * mm, flight.origin.code + " → " + flight.destination.code)

    qr_img = _qr_image(f"AEROVA|{booking.pnr}|{flight.flight_number}|{passenger.full_name}")
    qr_size = 26 * mm
    c.drawImage(
        qr_img,
        stub_w + ((page_w - stub_w) - qr_size) / 2,
        page_h - 60 * mm,
        width=qr_size,
        height=qr_size,
    )
    c.setFont("Helvetica", 7)
    c.setFillColor(SILVER)
    c.drawCentredString(stub_w + (page_w - stub_w) / 2, page_h - 66 * mm, f"SEAT {boarding_pass.seat.seat_number if boarding_pass.seat else '—'}")
    c.drawCentredString(stub_w + (page_w - stub_w) / 2, page_h - 71 * mm, f"GROUP {boarding_pass.boarding_group}")

    c.showPage()
    c.save()
    buf.seek(0)
    return buf


def issue_tickets(booking):
    """Create one e-ticket per passenger for a newly confirmed booking, with a rendered PDF."""
    from .models import Ticket

    tickets = []
    for passenger in booking.passengers.all():
        ticket, _created = Ticket.objects.get_or_create(booking=booking, passenger=passenger)
        pdf_buffer = generate_ticket_pdf(ticket)
        ticket.pdf_file.save(f"{ticket.ticket_number}.pdf", ContentFile(pdf_buffer.read()), save=True)
        tickets.append(ticket)
    return tickets


def issue_boarding_passes(*, booking, booking_flight):
    """Check a whole booking's passengers in for one flight leg, generating boarding passes."""
    from .models import BoardingPass, Ticket

    now = timezone.now()
    boarding_time = booking_flight.flight.departure_time - timedelta(minutes=40)
    passes = []
    for i, passenger in enumerate(booking.passengers.all()):
        ticket = Ticket.objects.filter(booking=booking, passenger=passenger).first()
        if not ticket:
            continue
        seat_res = booking.seat_reservations.filter(
            passenger=passenger, flight=booking_flight.flight, status="confirmed"
        ).first()
        group = "1" if passenger.passenger_type != "adult" or i == 0 else "3"
        bp, _created = BoardingPass.objects.update_or_create(
            ticket=ticket,
            booking_flight=booking_flight,
            defaults={
                "seat": seat_res.seat if seat_res else None,
                "boarding_group": group,
                "boarding_time": boarding_time,
                "barcode_data": f"{booking.pnr}{ticket.ticket_number}",
                "is_checked_in": True,
                "checked_in_at": now,
            },
        )
        pdf_buffer = generate_boarding_pass_pdf(bp)
        bp.pdf_file.save(f"boardingpass_{ticket.ticket_number}_{booking_flight.flight.flight_number}.pdf", ContentFile(pdf_buffer.read()), save=True)
        passes.append(bp)
    return passes
