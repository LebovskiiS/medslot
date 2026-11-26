import datetime as dt

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from clinics.queries import doctors_with_availability
from core.testing import make_clinic, make_doctor, make_slot


class DoctorSearchTests(TestCase):
    def setUp(self):
        self.clinic = make_clinic(city="Brooklyn")
        self.okafor = make_doctor(clinic=self.clinic, last_name="Okafor", specialty="Pediatrics")
        self.chen = make_doctor(clinic=self.clinic, first_name="Lena", last_name="Chen", specialty="Dermatology")

    def test_search_by_last_name(self):
        resp = self.client.get(reverse("clinics:doctor_search"), {"q": "oka"})
        self.assertContains(resp, "Dr. Daniel Okafor")
        self.assertNotContains(resp, "Dr. Lena Chen")

    def test_filter_by_specialty(self):
        resp = self.client.get(reverse("clinics:doctor_search"), {"specialty": "dermatology"})
        self.assertContains(resp, "Dr. Lena Chen")
        self.assertNotContains(resp, "Dr. Daniel Okafor")

    def test_query_is_escaped_when_echoed(self):
        resp = self.client.get(reverse("clinics:doctor_search"), {"q": "<b>x</b>"})
        self.assertContains(resp, "&lt;b&gt;x&lt;/b&gt;")
        self.assertNotContains(resp, "<b>x</b>")

    def test_inactive_clinic_is_hidden(self):
        self.clinic.is_active = False
        self.clinic.save()
        resp = self.client.get(reverse("clinics:doctor_search"))
        self.assertNotContains(resp, "Okafor")


class AvailabilityQueryTests(TestCase):
    def test_orders_by_free_slots_in_window(self):
        clinic = make_clinic(city="Queens")
        busy = make_doctor(clinic=clinic, last_name="Busy")
        open_ = make_doctor(clinic=clinic, last_name="Open")
        make_slot(busy, starts_in=dt.timedelta(days=1), is_booked=True)
        make_slot(busy, starts_in=dt.timedelta(days=2))
        make_slot(open_, starts_in=dt.timedelta(days=1))
        make_slot(open_, starts_in=dt.timedelta(days=3))
        make_slot(open_, starts_in=dt.timedelta(days=30))  # outside the window

        now = timezone.now()
        result = list(doctors_with_availability("Queens", now, now + dt.timedelta(days=7)))

        self.assertEqual([d.last_name for d in result], ["Open", "Busy"])
        self.assertEqual([d.free_slots for d in result], [2, 1])

    def test_other_city_excluded(self):
        make_slot(make_doctor(clinic=make_clinic(city="Hoboken")))
        now = timezone.now()
        self.assertEqual(list(doctors_with_availability("Queens", now, now + dt.timedelta(days=7))), [])


class DoctorDetailTests(TestCase):
    def test_shows_only_future_free_slots(self):
        doctor = make_doctor()
        free = make_slot(doctor, starts_in=dt.timedelta(days=1))
        make_slot(doctor, starts_in=dt.timedelta(days=1, hours=1), is_booked=True)
        resp = self.client.get(reverse("clinics:doctor_detail", args=[doctor.pk]))
        self.assertEqual(list(resp.context["slots"]), [free])
