import datetime as dt

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from appointments import services
from appointments.models import Appointment, Slot
from appointments.reports import doctor_load, no_show_summary
from clinics.models import StaffMembership
from core.testing import make_clinic, make_doctor, make_patient, make_slot, make_staff


class BookingTests(TestCase):
    def setUp(self):
        self.patient = make_patient()
        self.slot = make_slot()
        self.client.force_login(self.patient.user)

    def test_book_free_slot(self):
        resp = self.client.post(reverse("appointments:book_slot", args=[self.slot.pk]), {"reason": "Annual physical"})
        self.assertRedirects(resp, reverse("appointments:my_appointments"))
        appointment = Appointment.objects.get()
        self.assertEqual(appointment.reason, "Annual physical")
        self.assertEqual(appointment.price_cents, self.slot.doctor.visit_price_cents)
        self.slot.refresh_from_db()
        self.assertTrue(self.slot.is_booked)

    def test_cannot_double_book(self):
        services.book(make_patient(), self.slot.pk)
        resp = self.client.post(reverse("appointments:book_slot", args=[self.slot.pk]))
        self.assertRedirects(resp, reverse("clinics:doctor_detail", args=[self.slot.doctor_id]))
        self.assertEqual(Appointment.objects.count(), 1)

    def test_cannot_book_past_slot(self):
        past = make_slot(self.slot.doctor, starts_in=-dt.timedelta(hours=1))
        with self.assertRaises(services.SlotUnavailable):
            services.book(self.patient, past.pk)


class CancelTests(TestCase):
    def setUp(self):
        self.patient = make_patient()
        self.appointment = services.book(self.patient, make_slot().pk)
        self.client.force_login(self.patient.user)

    def test_cancel_frees_slot(self):
        resp = self.client.post(reverse("appointments:cancel", args=[self.appointment.pk]))
        self.assertRedirects(resp, reverse("appointments:my_appointments"))
        self.appointment.refresh_from_db()
        self.assertEqual(self.appointment.status, Appointment.Status.CANCELLED)
        self.assertFalse(Slot.objects.get(pk=self.appointment.slot_id).is_booked)

    def test_cannot_cancel_someone_elses_appointment(self):
        self.client.force_login(make_patient().user)
        resp = self.client.post(reverse("appointments:cancel", args=[self.appointment.pk]))
        self.assertEqual(resp.status_code, 404)

    def test_widget_api_cancel(self):
        resp = self.client.post(reverse("appointments:api_cancel", args=[self.appointment.pk]))
        self.assertEqual(resp.json(), {"id": self.appointment.pk, "status": "cancelled"})


class StaffViewsTests(TestCase):
    def setUp(self):
        self.clinic = make_clinic()
        self.doctor = make_doctor(clinic=self.clinic)
        self.staff = make_staff(self.clinic)
        self.patient = make_patient(last_name="Haddad", phone="+12125550199")
        self.appointment = services.book(self.patient, make_slot(self.doctor).pk)

    def test_patients_cannot_open_reception(self):
        self.client.force_login(self.patient.user)
        self.assertEqual(self.client.get(reverse("appointments:staff_dashboard")).status_code, 403)

    def test_search_by_last_name(self):
        self.client.force_login(self.staff)
        resp = self.client.get(reverse("appointments:staff_search"), {"q": "Hadd"})
        self.assertEqual(len(resp.context["rows"]), 1)
        self.assertContains(resp, "Haddad, Maya")

    def test_search_does_not_leak_other_clinics(self):
        other_patient = make_patient(last_name="Haddad")
        services.book(other_patient, make_slot().pk)  # slot at a different clinic
        self.client.force_login(self.staff)
        resp = self.client.get(reverse("appointments:staff_search"), {"q": "Haddad"})
        self.assertEqual(len(resp.context["rows"]), 1)

    def test_mark_no_show(self):
        self.client.force_login(self.staff)
        self.client.post(reverse("appointments:mark_status", args=[self.appointment.pk]), {"status": "no_show"})
        self.appointment.refresh_from_db()
        self.assertEqual(self.appointment.status, Appointment.Status.NO_SHOW)


class ReportTests(TestCase):
    def setUp(self):
        self.clinic = make_clinic()
        self.doctor = make_doctor(clinic=self.clinic)
        self.start = timezone.now()
        self.end = self.start + dt.timedelta(days=7)

    def test_doctor_load(self):
        booked = make_slot(self.doctor, starts_in=dt.timedelta(days=1))
        make_slot(self.doctor, starts_in=dt.timedelta(days=2))
        services.book(make_patient(), booked.pk)
        (row,) = doctor_load(self.clinic.pk, self.start, self.end)
        self.assertEqual((row["total_slots"], row["booked_slots"], row["utilization"]), (2, 1, 0.5))

    def test_no_show_summary_ignores_cancellations(self):
        a = services.book(make_patient(), make_slot(self.doctor, starts_in=dt.timedelta(days=1)).pk)
        b = services.book(make_patient(), make_slot(self.doctor, starts_in=dt.timedelta(days=2)).pk)
        c = services.book(make_patient(), make_slot(self.doctor, starts_in=dt.timedelta(days=3)).pk)
        Appointment.objects.filter(pk=a.pk).update(status=Appointment.Status.NO_SHOW)
        services.cancel(c)
        summary = no_show_summary(self.clinic.pk, self.start, self.end)
        self.assertEqual(summary, {"total": 2, "no_shows": 1, "rate": 0.5})
        self.assertIsNotNone(b)

    def test_reports_page_for_manager(self):
        manager = make_staff(self.clinic, role=StaffMembership.Role.MANAGER)
        self.client.force_login(manager)
        today = timezone.localdate()
        resp = self.client.get(
            reverse("appointments:staff_reports"),
            {"date_from": today.isoformat(), "date_to": (today + dt.timedelta(days=7)).isoformat()},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.context["summary"]["total"], 0)
