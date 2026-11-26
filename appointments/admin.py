from django.contrib import admin

from .models import Appointment, Slot


@admin.register(Slot)
class SlotAdmin(admin.ModelAdmin):
    list_display = ("doctor", "starts_at", "ends_at", "is_booked")
    list_filter = ("is_booked", "doctor__clinic")
    date_hierarchy = "starts_at"


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ("patient", "slot", "status", "price_cents", "created_at")
    list_filter = ("status", "slot__doctor__clinic")
    search_fields = ("patient__last_name", "patient__phone")
    raw_id_fields = ("patient", "slot")
