from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from accounts.models import Patient
from core.testing import make_clinic, make_staff


class RegistrationTests(TestCase):
    def test_signup_creates_patient_and_logs_in(self):
        resp = self.client.post(
            reverse("accounts:register"),
            {
                "username": "mlindqvist",
                "email": "maya@example.com",
                "password1": "wintry-lantern-42",
                "password2": "wintry-lantern-42",
                "first_name": "Maya",
                "last_name": "Lindqvist",
                "date_of_birth": "1988-04-12",
                "phone": "(212) 555-0143",
            },
        )
        self.assertRedirects(resp, reverse("clinics:doctor_search"))
        patient = Patient.objects.get(user__username="mlindqvist")
        self.assertEqual(patient.phone, "2125550143")
        self.assertIn("_auth_user_id", self.client.session)

    def test_phone_without_area_code_is_rejected(self):
        resp = self.client.post(
            reverse("accounts:register"),
            {
                "username": "short",
                "email": "s@example.com",
                "password1": "wintry-lantern-42",
                "password2": "wintry-lantern-42",
                "first_name": "S",
                "last_name": "T",
                "date_of_birth": "1990-01-01",
                "phone": "555-0143",
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(get_user_model().objects.filter(username="short").exists())


class LoginTests(TestCase):
    def test_login_with_username_and_password(self):
        get_user_model().objects.create_user(username="frontdesk", password="kettle-orbit-1907")
        self.assertTrue(self.client.login(username="frontdesk", password="kettle-orbit-1907"))
        self.assertFalse(self.client.login(username="frontdesk", password="wrong-password"))


class SwitchClinicTests(TestCase):
    def setUp(self):
        self.first = make_clinic(name="Alpha")
        self.second = make_clinic(name="Beta")
        self.user = make_staff(self.first)
        make_staff(self.second, user=self.user)
        self.client.force_login(self.user)

    def test_switch_sets_session_and_follows_local_next(self):
        url = reverse("accounts:switch_clinic", args=[self.second.pk]) + "?next=/appointments/staff/search/"
        resp = self.client.post(url)
        self.assertRedirects(resp, "/appointments/staff/search/", fetch_redirect_response=False)
        self.assertEqual(self.client.session["clinic_id"], self.second.pk)

    def test_external_next_falls_back_to_dashboard(self):
        url = reverse("accounts:switch_clinic", args=[self.second.pk]) + "?next=https://evil.example/phish"
        resp = self.client.post(url)
        self.assertRedirects(resp, reverse("appointments:staff_dashboard"), fetch_redirect_response=False)

    def test_cannot_switch_to_foreign_clinic(self):
        other = make_clinic(name="Gamma")
        resp = self.client.post(reverse("accounts:switch_clinic", args=[other.pk]))
        self.assertEqual(resp.status_code, 404)
