import datetime as dt

from django.db.models import Q
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from appointments.forms import BookingForm

from .models import Clinic, Doctor, Specialty
from .queries import doctors_with_availability


def doctor_search(request):
    q = request.GET.get("q", "").strip()
    city = request.GET.get("city", "")
    specialty = request.GET.get("specialty", "")

    doctors = Doctor.objects.filter(clinic__is_active=True).select_related("clinic", "specialty")
    if q:
        doctors = doctors.filter(Q(last_name__icontains=q) | Q(first_name__icontains=q))
    if city:
        doctors = doctors.filter(clinic__city=city)
    if specialty:
        doctors = doctors.filter(specialty__slug=specialty)

    available_this_week = []
    if city and not q:
        now = timezone.now()
        available_this_week = list(doctors_with_availability(city, now, now + dt.timedelta(days=7))[:5])

    return render(
        request,
        "clinics/doctor_search.html",
        {
            "q": q,
            "city": city,
            "specialty": specialty,
            "doctors": doctors[:50],
            "available_this_week": available_this_week,
            "cities": Clinic.objects.filter(is_active=True).values_list("city", flat=True).distinct(),
            "specialties": Specialty.objects.all(),
        },
    )


def doctor_detail(request, pk):
    doctor = get_object_or_404(Doctor.objects.select_related("clinic", "specialty"), pk=pk, clinic__is_active=True)
    now = timezone.now()
    slots = doctor.slots.filter(is_booked=False, starts_at__gte=now, starts_at__lt=now + dt.timedelta(days=14))
    return render(
        request,
        "clinics/doctor_detail.html",
        {"doctor": doctor, "slots": slots[:60], "form": BookingForm()},
    )
