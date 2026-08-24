from django.contrib import admin

from .models import Aircraft, Airline, Airport, Fare, Flight, Seat


@admin.register(Airport)
class AirportAdmin(admin.ModelAdmin):
    list_display = ("code", "city", "name", "country")
    search_fields = ("code", "city", "name", "country")
    ordering = ("city",)


@admin.register(Airline)
class AirlineAdmin(admin.ModelAdmin):
    list_display = ("code", "name")
    search_fields = ("code", "name")


@admin.register(Aircraft)
class AircraftAdmin(admin.ModelAdmin):
    list_display = ("name", "manufacturer", "total_passengers", "range_km", "cruising_speed_kmh")
    search_fields = ("name", "manufacturer", "model_code")


class FareInline(admin.TabularInline):
    model = Fare
    extra = 1


@admin.register(Flight)
class FlightAdmin(admin.ModelAdmin):
    list_display = (
        "flight_number",
        "airline",
        "origin",
        "destination",
        "departure_time",
        "arrival_time",
        "stops",
        "is_active",
    )
    list_filter = ("airline", "origin", "destination", "is_active", "stops")
    search_fields = ("flight_number", "origin__code", "destination__code")
    date_hierarchy = "departure_time"
    inlines = [FareInline]
    autocomplete_fields = ["origin", "destination", "aircraft", "airline"]


@admin.register(Seat)
class SeatAdmin(admin.ModelAdmin):
    list_display = ("flight", "seat_number", "cabin_class", "seat_type", "is_active")
    list_filter = ("cabin_class", "seat_type", "is_active")
    search_fields = ("seat_number", "flight__flight_number")
