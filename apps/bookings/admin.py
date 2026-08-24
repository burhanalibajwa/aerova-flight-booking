from django.contrib import admin

from .models import AddOn, Booking, BookingAddOn, BookingFlight, Passenger, SeatReservation


class BookingFlightInline(admin.TabularInline):
    model = BookingFlight
    extra = 0


class PassengerInline(admin.TabularInline):
    model = Passenger
    extra = 0


class BookingAddOnInline(admin.TabularInline):
    model = BookingAddOn
    extra = 0


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("pnr", "user", "status", "trip_type", "total_passengers", "total", "created_at")
    list_filter = ("status", "trip_type")
    search_fields = ("pnr", "user__username", "contact_email")
    inlines = [BookingFlightInline, PassengerInline, BookingAddOnInline]
    readonly_fields = ("pnr",)


@admin.register(Passenger)
class PassengerAdmin(admin.ModelAdmin):
    list_display = ("first_name", "last_name", "passenger_type", "booking", "passport_number")
    search_fields = ("first_name", "last_name", "passport_number", "booking__pnr")
    list_filter = ("passenger_type",)


@admin.register(SeatReservation)
class SeatReservationAdmin(admin.ModelAdmin):
    list_display = ("seat", "passenger", "flight", "status", "held_until")
    list_filter = ("status",)
    search_fields = ("seat__seat_number", "passenger__last_name", "booking__pnr")


@admin.register(AddOn)
class AddOnAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "price", "is_active")
    list_filter = ("category", "is_active")
    search_fields = ("name",)


@admin.register(BookingAddOn)
class BookingAddOnAdmin(admin.ModelAdmin):
    list_display = ("booking", "addon", "quantity", "unit_price")
    search_fields = ("booking__pnr", "addon__name")
