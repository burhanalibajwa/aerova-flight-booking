from django.contrib import admin

from .models import BoardingPass, Ticket


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ("ticket_number", "passenger", "booking", "issued_at")
    search_fields = ("ticket_number", "passenger__last_name", "booking__pnr")


@admin.register(BoardingPass)
class BoardingPassAdmin(admin.ModelAdmin):
    list_display = ("ticket", "booking_flight", "seat", "boarding_group", "is_checked_in")
    list_filter = ("is_checked_in", "boarding_group")
    search_fields = ("ticket__ticket_number", "ticket__booking__pnr")
