from django.contrib import admin

from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("provider_payment_id", "appointment", "amount_cents", "currency", "status", "updated_at")
    list_filter = ("status", "currency")
    search_fields = ("provider_payment_id",)
    raw_id_fields = ("appointment",)
    readonly_fields = ("created_at", "updated_at")
