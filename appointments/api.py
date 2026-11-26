"""JSON endpoints used by the booking widget that clinics embed on their own sites."""
import datetime as dt

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from clinics.models import Doctor

from . import services
from .models import Appointment


@require_GET
def free_slots(request, doctor_pk):
    doctor = get_object_or_404(Doctor, pk=doctor_pk, clinic__is_active=True)
    now = timezone.now()
    slots = doctor.slots.filter(is_booked=False, starts_at__gte=now, starts_at__lt=now + dt.timedelta(days=14))[:50]
    return JsonResponse(
        {
            "doctor": doctor.full_name,
            "slots": [{"id": s.pk, "starts_at": s.starts_at.isoformat()} for s in slots],
        }
    )


@csrf_exempt
@login_required
@require_POST
def cancel(request, pk):
    appointment = get_object_or_404(Appointment, pk=pk, patient__user=request.user)
    services.cancel(appointment)
    return JsonResponse({"id": appointment.pk, "status": appointment.status})
