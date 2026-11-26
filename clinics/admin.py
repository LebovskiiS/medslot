from django.contrib import admin

from .models import Clinic, Doctor, Specialty, StaffMembership


@admin.register(Clinic)
class ClinicAdmin(admin.ModelAdmin):
    list_display = ("name", "city", "phone", "is_active")
    list_filter = ("city", "is_active")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Specialty)
class SpecialtyAdmin(admin.ModelAdmin):
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = ("last_name", "first_name", "specialty", "clinic", "accepts_new_patients")
    list_filter = ("clinic", "specialty", "accepts_new_patients")
    search_fields = ("last_name", "first_name")


@admin.register(StaffMembership)
class StaffMembershipAdmin(admin.ModelAdmin):
    list_display = ("user", "clinic", "role")
    list_filter = ("clinic", "role")
    raw_id_fields = ("user",)
