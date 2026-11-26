import datetime as dt
import logging

import requests
from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone

from appointments.models import Appointment

from . import sms
from .links import make_cancel_token

logger = logging.getLogger(__name__)


def due_for_reminder(now=None):
    """Booked appointments starting 23-25 hours from now that have not been reminded yet."""
    now = now or timezone.now()
    return Appointment.objects.filter(
        status=Appointment.Status.BOOKED,
        reminder_sent_at__isnull=True,
        slot__starts_at__gte=now + dt.timedelta(hours=23),
        slot__starts_at__lt=now + dt.timedelta(hours=25),
    ).select_related("patient__user", "slot__doctor__clinic")


def send_reminder(appointment):
    patient = appointment.patient
    starts = timezone.localtime(appointment.slot.starts_at)
    cancel_url = settings.SITE_URL + reverse("appointments:cancel_by_link", args=[make_cancel_token(appointment)])
    body = render_to_string(
        "notifications/reminder.txt",
        {"appointment": appointment, "patient": patient, "starts": starts, "cancel_url": cancel_url},
    )
    send_mail(f"Reminder: your visit on {starts:%b %d}", body, None, [patient.user.email])

    if patient.sms_reminders:
        try:
            text = f"Medslot: visit with {appointment.slot.doctor} {starts:%b %d %I:%M %p}. Cancel: {cancel_url}"
            sms.send(patient.phone, text)
        except requests.RequestException:
            logger.exception("SMS reminder failed for appointment %s", appointment.pk)

    appointment.reminder_sent_at = timezone.now()
    appointment.save(update_fields=["reminder_sent_at"])
