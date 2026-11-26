"""Small factories shared by the app test suites."""
import datetime as dt
import itertools

from django.contrib.auth import get_user_model
from django.utils import timezone

from accounts.models import Patient
from appointments.models import Slot
from clinics.models import Clinic, Doctor, Specialty, StaffMembership

_seq = itertools.count(1)


def make_user(username=None, **extra):
    username = username or f"user{next(_seq)}"
    return get_user_model().objects.create_user(
        username=username, email=f"{username}@example.com", password="correct-horse-battery", **extra
    )


def make_patient(user=None, **fields):
    user = user or make_user()
    defaults = {
        "first_name": "Maya",
        "last_name": "Lindqvist",
        "date_of_birth": dt.date(1988, 4, 12),
        "phone": "+12125550143",
    }
    defaults.update(fields)
    return Patient.objects.create(user=user, **defaults)


def make_clinic(**fields):
    n = next(_seq)
    defaults = {"name": f"Harbor Clinic {n}", "slug": f"harbor-{n}", "city": "Brooklyn", "address": "12 Water St"}
    defaults.update(fields)
    return Clinic.objects.create(**defaults)


def make_doctor(clinic=None, specialty="Family medicine", **fields):
    clinic = clinic or make_clinic()
    spec, _ = Specialty.objects.get_or_create(name=specialty, defaults={"slug": specialty.lower().replace(" ", "-")})
    defaults = {"first_name": "Daniel", "last_name": "Okafor", "visit_price_cents": 15000}
    defaults.update(fields)
    return Doctor.objects.create(clinic=clinic, specialty=spec, **defaults)


def make_slot(doctor=None, starts_in=dt.timedelta(days=2), minutes=20, **fields):
    doctor = doctor or make_doctor()
    start = (timezone.now() + starts_in).replace(second=0, microsecond=0)
    return Slot.objects.create(doctor=doctor, starts_at=start, ends_at=start + dt.timedelta(minutes=minutes), **fields)


def make_staff(clinic, role=StaffMembership.Role.RECEPTION, user=None):
    user = user or make_user()
    StaffMembership.objects.create(user=user, clinic=clinic, role=role)
    return user
