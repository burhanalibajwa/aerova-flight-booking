from django.contrib import admin

from .models import Profile, SavedPassenger


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "phone", "tier", "nationality")
    list_filter = ("tier",)
    search_fields = ("user__username", "user__email", "phone", "passport_number")


@admin.register(SavedPassenger)
class SavedPassengerAdmin(admin.ModelAdmin):
    list_display = ("first_name", "last_name", "user", "nationality", "passport_number")
    search_fields = ("first_name", "last_name", "passport_number", "user__username")
