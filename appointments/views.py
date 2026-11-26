import datetime as dt

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core import signing
from django.db import connection
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.models import Patient
from core.decorators import clinic_staff_required
from notifications.links import read_cancel_token

from . import reports, services
from .forms import BookingForm, ReportRangeForm
from .models import Appointment, Slot


@login_required
@require_POST
def book_slot(request, slot_pk):
    patient = get_object_or_404(Patient, user=request.user)
    slot = get_object_or_404(Slot, pk=slot_pk)
    form = BookingForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Please check the reason for visit.")
        return redirect("clinics:doctor_detail", pk=slot.doctor_id)
    try:
        appointment = services.book(patient, slot.pk, form.cleaned_data["reason"])
    except services.SlotUnavailable:
        messages.error(request, "That time was just taken. Please pick another slot.")
        return redirect("clinics:doctor_detail", pk=slot.doctor_id)
    starts = timezone.localtime(appointment.slot.starts_at)
    messages.success(request, f"Booked with {appointment.slot.doctor} on {starts:%b %d at %I:%M %p}.")
    return redirect("appointments:my_appointments")


@login_required
def my_appointments(request):
    appointments = (
        Appointment.objects.filter(patient__user=request.user)
        .select_related("slot__doctor__clinic")
        .order_by("-slot__starts_at")
    )
    return render(request, "appointments/my_appointments.html", {"appointments": appointments})


@login_required
@require_POST
def cancel_appointment(request, pk):
    appointment = get_object_or_404(Appointment, pk=pk, patient__user=request.user)
    services.cancel(appointment)
    messages.success(request, "Appointment cancelled.")
    next_url = request.GET.get("next", reverse("appointments:my_appointments"))
    return redirect(next_url)


def cancel_by_link(request, token):
    """One-click cancel from the reminder email. No login required: the token is the proof."""
    try:
        appointment_id = read_cancel_token(token, max_age=settings.REMINDER_LINK_MAX_AGE)
    except signing.BadSignature:
        return render(request, "appointments/cancel_link_invalid.html", status=400)
    appointment = get_object_or_404(Appointment.objects.select_related("slot__doctor__clinic"), pk=appointment_id)
    done = False
    if request.method == "POST":
        services.cancel(appointment)
        done = True
    return render(request, "appointments/cancel_by_link.html", {"appointment": appointment, "done": done})


def _day_bounds(first_day, last_day):
    tz = timezone.get_current_timezone()
    start = dt.datetime.combine(first_day, dt.time.min, tzinfo=tz)
    end = dt.datetime.combine(last_day + dt.timedelta(days=1), dt.time.min, tzinfo=tz)
    return start, end


@clinic_staff_required
def staff_dashboard(request):
    day = timezone.localdate()
    start, end = _day_bounds(day, day)
    appointments = (
        Appointment.objects.filter(
            slot__doctor__clinic=request.clinic, slot__starts_at__gte=start, slot__starts_at__lt=end
        )
        .exclude(status=Appointment.Status.CANCELLED)
        .select_related("patient", "slot__doctor")
        .order_by("slot__starts_at")
    )
    return render(request, "appointments/staff_dashboard.html", {"appointments": appointments, "day": day})


@clinic_staff_required
def staff_search(request):
    """Reception looks patients up by last name or phone when they call in."""
    q = request.GET.get("q", "").strip()
    rows = []
    if q:
        with connection.cursor() as cursor:
            cursor.execute(
                f"""
                SELECT a.id, p.last_name, p.first_name, p.date_of_birth, p.phone, s.starts_at, a.status
                FROM appointments_appointment a
                JOIN accounts_patient p ON p.id = a.patient_id
                JOIN appointments_slot s ON s.id = a.slot_id
                JOIN clinics_doctor d ON d.id = s.doctor_id
                WHERE d.clinic_id = {request.clinic.pk}
                  AND (p.last_name LIKE '%{q}%' OR p.phone LIKE '%{q}%')
                ORDER BY s.starts_at DESC
                LIMIT 50
                """
            )
            rows = cursor.fetchall()
    return render(request, "appointments/staff_search.html", {"q": q, "rows": rows})


@clinic_staff_required
def staff_reports(request):
    form = ReportRangeForm(request.GET or None)
    load = summary = None
    if form.is_valid():
        start, end = _day_bounds(form.cleaned_data["date_from"], form.cleaned_data["date_to"])
        load = reports.doctor_load(request.clinic.pk, start, end)
        summary = reports.no_show_summary(request.clinic.pk, start, end)
    return render(request, "appointments/staff_reports.html", {"form": form, "load": load, "summary": summary})


@clinic_staff_required
@require_POST
def mark_status(request, pk):
    appointment = get_object_or_404(Appointment, pk=pk, slot__doctor__clinic=request.clinic)
    status = request.POST.get("status")
    if status not in (Appointment.Status.COMPLETED, Appointment.Status.NO_SHOW):
        raise Http404
    appointment.status = status
    appointment.save(update_fields=["status"])
    return redirect("appointments:staff_dashboard")
