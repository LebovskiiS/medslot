import logging

from django.db import transaction

from appointments.models import Appointment

from .models import Payment

logger = logging.getLogger(__name__)

STATUS_BY_EVENT = {
    "payment.succeeded": Payment.Status.PAID,
    "payment.failed": Payment.Status.FAILED,
    "payment.refunded": Payment.Status.REFUNDED,
}


@transaction.atomic
def handle_event(event):
    """Apply one Medpay webhook event. Safe to call twice with the same event."""
    status = STATUS_BY_EVENT.get(event["type"])
    if status is None:
        logger.info("Ignoring Medpay event type %s", event["type"])
        return None

    data = event["data"]
    appointment = Appointment.objects.get(pk=int(data["metadata"]["appointment_id"]))
    payment, created = Payment.objects.select_for_update().get_or_create(
        provider_payment_id=data["id"],
        defaults={"appointment": appointment, "amount_cents": data["amount"], "currency": data["currency"]},
    )
    if payment.appointment_id != appointment.pk:
        raise ValueError(f"payment {data['id']} belongs to another appointment")
    if payment.status != status:
        payment.status = status
        payment.save(update_fields=["status", "updated_at"])
    return payment
