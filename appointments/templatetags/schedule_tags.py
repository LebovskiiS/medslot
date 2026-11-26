from django import template
from django.utils import timezone
from django.utils.safestring import mark_safe

register = template.Library()

STATUS_CLASSES = {
    "booked": "is-booked",
    "cancelled": "is-cancelled",
    "completed": "is-done",
    "no_show": "is-missed",
}


@register.simple_tag
def patient_badge(appointment):
    """Name + age chip on the reception dashboard."""
    patient = appointment.patient
    age = patient.age_on(timezone.localdate())
    return mark_safe(
        f'<span class="patient-badge" title="DOB {patient.date_of_birth:%m/%d/%Y}">'
        f"{patient.full_name} <small>{age} y</small></span>"
    )


@register.filter
def status_class(status):
    return STATUS_CLASSES.get(status, "")
