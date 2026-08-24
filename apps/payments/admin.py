from django.contrib import admin

from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("transaction_reference", "booking", "method", "status", "amount", "currency", "created_at")
    list_filter = ("status", "method")
    search_fields = ("transaction_reference", "booking__pnr", "cardholder_name")
    readonly_fields = ("transaction_reference", "card_last4", "card_brand")
