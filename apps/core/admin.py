from django.contrib import admin

from .models import ContactMessage, NewsletterSubscriber, Offer


@admin.register(Offer)
class OfferAdmin(admin.ModelAdmin):
    list_display = ("title", "origin", "destination", "starting_price", "is_active", "order")
    list_filter = ("is_active",)
    search_fields = ("title", "origin__code", "destination__code")
    autocomplete_fields = ["origin", "destination"]


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "subject", "is_resolved", "created_at")
    list_filter = ("is_resolved",)
    search_fields = ("name", "email", "subject")


@admin.register(NewsletterSubscriber)
class NewsletterSubscriberAdmin(admin.ModelAdmin):
    list_display = ("email", "is_active", "created_at")
    search_fields = ("email",)
