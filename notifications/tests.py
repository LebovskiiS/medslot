import datetime as dt
from io import StringIO
from unittest import mock

from django.core import mail, signing
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from appointments import services
from appointments.models import Appointment
from core.testing import make_patient, make_slot
from notifications.links import make_cancel_token, read_cancel_token


class CancelTokenTests(TestCase):
    def setUp(self):
        self.appointment = services.book(make_patient(), make_slot().pk)

    def test_round_trip(self):
        token = make_cancel_token(self.appointment)
        self.assertEqual(read_cancel_token(token, max_age=60), self.appointment.pk)

    def test_tampered_token_is_rejected(self):
        token = make_cancel_token(self.appointment)
        with self.assertRaises(signing.BadSignature):
            read_cancel_token(token[:-2] + "xx", max_age=60)

    def test_token_dies_with_secret_rotation(self):
        token = make_cancel_token(self.appointment)
        with override_settings(SECRET_KEY="rotated-secret-key-for-test"):
            with self.assertRaises(signing.BadSignature):
                read_cancel_token(token, max_age=60)

    def test_cancel_link_page(self):
        url = reverse("appointments:cancel_by_link", args=[make_cancel_token(self.appointment)])
        self.assertContains(self.client.get(url), "Cancel this appointment?")
        self.client.post(url)
        self.appointment.refresh_from_db()
        self.assertEqual(self.appointment.status, Appointment.Status.CANCELLED)

    def test_garbage_link_is_400(self):
        resp = self.client.get(reverse("appointments:cancel_by_link", args=["nope"]))
        self.assertEqual(resp.status_code, 400)


class ReminderCommandTests(TestCase):
    def test_sends_once_for_tomorrows_visits(self):
        tomorrow = services.book(make_patient(), make_slot(starts_in=dt.timedelta(hours=24)).pk)
        services.book(make_patient(), make_slot(starts_in=dt.timedelta(days=3)).pk)

        call_command("send_reminders", stdout=StringIO())
        call_command("send_reminders", stdout=StringIO())

        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("/appointments/cancel/", mail.outbox[0].body)
        tomorrow.refresh_from_db()
        self.assertIsNotNone(tomorrow.reminder_sent_at)

    @override_settings(SMS_API_URL="https://sms.example/api/send", SMS_API_TOKEN="t")
    def test_sms_failure_does_not_block_email(self):
        import requests

        services.book(make_patient(), make_slot(starts_in=dt.timedelta(hours=24)).pk)
        with (
            mock.patch("notifications.sms.requests.post", side_effect=requests.ConnectionError),
            self.assertLogs("notifications.reminders", level="ERROR"),
        ):
            call_command("send_reminders", stdout=StringIO())
        self.assertEqual(len(mail.outbox), 1)
