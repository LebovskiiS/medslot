from django.conf import settings
from django.db import models


class Clinic(models.Model):
    name = models.CharField(max_length=150)
    slug = models.SlugField(unique=True)
    address = models.CharField(max_length=255)
    city = models.CharField(max_length=100, db_index=True)
    phone = models.CharField(max_length=20, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Specialty(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "specialties"

    def __str__(self):
        return self.name


class Doctor(models.Model):
    clinic = models.ForeignKey(Clinic, on_delete=models.CASCADE, related_name="doctors")
    specialty = models.ForeignKey(Specialty, on_delete=models.PROTECT, related_name="doctors")
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    bio = models.TextField(blank=True)
    accepts_new_patients = models.BooleanField(default=True)
    visit_price_cents = models.PositiveIntegerField(default=15000)

    class Meta:
        ordering = ["last_name", "first_name"]

    def __str__(self):
        return self.full_name

    @property
    def full_name(self):
        return f"Dr. {self.first_name} {self.last_name}"


class StaffMembership(models.Model):
    class Role(models.TextChoices):
        RECEPTION = "reception", "Reception"
        MANAGER = "manager", "Clinic manager"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="memberships")
    clinic = models.ForeignKey(Clinic, on_delete=models.CASCADE, related_name="staff")
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.RECEPTION)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "clinic"], name="unique_staff_membership")]

    def __str__(self):
        return f"{self.user} @ {self.clinic} ({self.role})"
