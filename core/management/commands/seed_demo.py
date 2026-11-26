"""Fill a local database with synthetic clinics, doctors, slots and patients.

Every name, phone number and date of birth here is generated. Do not run
against production.
"""
import datetime as dt
import random

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import Patient
from appointments.models import Slot
from clinics.models import Clinic, Doctor, Specialty, StaffMembership

FIRST_NAMES = ["Ava", "Noah", "Mia", "Liam", "Zoe", "Ethan", "Nora", "Omar", "Iris", "Leo", "Ruth", "Kai"]
LAST_NAMES = ["Alvarez", "Brennan", "Chen", "Dubois", "Eriksen", "Fofana", "Gupta", "Haddad", "Ito", "Kowalski"]
SPECIALTIES = ["Family medicine", "Pediatrics", "Dermatology", "Cardiology", "Physical therapy"]
CLINICS = [
    ("Harbor Family Health", "Brooklyn", "212 Court St"),
    ("Northside Medical Group", "Queens", "88-14 37th Ave"),
    ("Riverbend Pediatrics", "Hoboken", "500 Washington St"),
]


class Command(BaseCommand):
    help = "Create synthetic demo data for local development."

    def add_arguments(self, parser):
        parser.add_argument("--password", required=True, help="Password for every demo account.")
        parser.add_argument("--patients", type=int, default=40)
        parser.add_argument("--days", type=int, default=14)
        parser.add_argument("--seed", type=int, default=7)

    @transaction.atomic
    def handle(self, *args, **options):
        rng = random.Random(options["seed"])
        User = get_user_model()
        password = options["password"]

        specialties = [
            Specialty.objects.get_or_create(name=name, defaults={"slug": name.lower().replace(" ", "-")})[0]
            for name in SPECIALTIES
        ]

        doctors = []
        for name, city, address in CLINICS:
            clinic, _ = Clinic.objects.get_or_create(
                slug=name.lower().replace(" ", "-"),
                defaults={"name": name, "city": city, "address": address, "phone": "+12125550100"},
            )
            staff = User.objects.create_user(username=f"front-{clinic.slug}", password=password)
            StaffMembership.objects.create(user=staff, clinic=clinic, role=StaffMembership.Role.RECEPTION)
            for _ in range(4):
                doctors.append(
                    Doctor.objects.create(
                        clinic=clinic,
                        specialty=rng.choice(specialties),
                        first_name=rng.choice(FIRST_NAMES),
                        last_name=rng.choice(LAST_NAMES),
                        visit_price_cents=rng.choice([9000, 12000, 15000, 22000]),
                    )
                )

        today = timezone.localdate()
        tz = timezone.get_current_timezone()
        for doctor in doctors:
            for offset in range(1, options["days"] + 1):
                day = today + dt.timedelta(days=offset)
                if day.weekday() >= 5:
                    continue
                start = dt.datetime.combine(day, dt.time(9, 0), tzinfo=tz)
                for i in range(16):
                    begins = start + dt.timedelta(minutes=30 * i)
                    Slot.objects.create(doctor=doctor, starts_at=begins, ends_at=begins + dt.timedelta(minutes=25))

        for i in range(options["patients"]):
            user = User.objects.create_user(
                username=f"patient{i:03d}", email=f"patient{i:03d}@example.com", password=password
            )
            Patient.objects.create(
                user=user,
                first_name=rng.choice(FIRST_NAMES),
                last_name=rng.choice(LAST_NAMES),
                date_of_birth=dt.date(rng.randint(1950, 2015), rng.randint(1, 12), rng.randint(1, 28)),
                phone=f"+1212555{rng.randint(1000, 9999)}",
            )

        self.stdout.write(self.style.SUCCESS(f"Created {len(doctors)} doctors and {options['patients']} patients."))
