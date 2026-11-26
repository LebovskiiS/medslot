from django.db import transaction
from django.utils import timezone

from .models import Appointment, Slot


class SlotUnavailable(Exception):
    pass


@transaction.atomic
def book(patient, slot_id, reason=""):
    slot = Slot.objects.select_for_update().select_related("doctor").get(pk=slot_id)
    if slot.is_booked or slot.starts_at <= timezone.now():
        raise SlotUnavailable(slot_id)
    slot.is_booked = True
    slot.save(update_fields=["is_booked"])
    return Appointment.objects.create(
        patient=patient,
        slot=slot,
        reason=reason,
        price_cents=slot.doctor.visit_price_cents,
    )


@transaction.atomic
def cancel(appointment):
    """Cancel a booked appointment and give the slot back. No-op for other states."""
    if appointment.status != Appointment.Status.BOOKED:
        return appointment
    appointment.status = Appointment.Status.CANCELLED
    appointment.cancelled_at = timezone.now()
    appointment.save(update_fields=["status", "cancelled_at"])
    Slot.objects.filter(pk=appointment.slot_id).update(is_booked=False)
    return appointment
