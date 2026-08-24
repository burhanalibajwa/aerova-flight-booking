from django.contrib import admin

from .models import Destination


@admin.register(Destination)
class DestinationAdmin(admin.ModelAdmin):
    list_display = ("name", "airport", "is_featured", "order", "starting_price")
    list_filter = ("is_featured",)
    search_fields = ("name", "airport__code", "airport__city")
    prepopulated_fields = {"slug": ("name",)}
    autocomplete_fields = ["airport"]
