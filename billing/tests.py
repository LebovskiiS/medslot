import hashlib
import hmac
import json
import time

from django.test import TestCase, override_settings
from django.urls import reverse

from appointments import services
from billing.models import Payment
from core.testing import make_patient, make_slot

SECRET = "test-webhook-secret"


def signed_headers(body, secret=SECRET, timestamp=None):
    ts = str(int(timestamp if timestamp is not None else time.time()))
    sig = hmac.new(secret.encode(), ts.encode() + b"." + body, hashlib.sha256).hexdigest()
    return {"HTTP_X_MEDPAY_TIMESTAMP": ts, "HTTP_X_MEDPAY_SIGNATURE": sig}


class MedpayWebhookTests(TestCase):
    def setUp(self):
        self.appointment = services.book(make_patient(), make_slot().pk)
        self.url = reverse("billing:medpay_webhook")

    def event(self, type_="payment.succeeded", payment_id="pay_001"):
        return json.dumps(
            {
                "type": type_,
                "data": {
                    "id": payment_id,
                    "amount": 15000,
                    "currency": "usd",
                    "metadata": {"appointment_id": str(self.appointment.pk)},
                },
            }
        ).encode()

    def post(self, body, **headers):
        return self.client.post(self.url, body, content_type="application/json", **headers)

    def test_signed_event_marks_payment_paid(self):
        body = self.event()
        resp = self.post(body, **signed_headers(body))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(Payment.objects.get().status, Payment.Status.PAID)

    def test_replayed_event_is_idempotent(self):
        body = self.event()
        self.post(body, **signed_headers(body))
        self.post(body, **signed_headers(body))
        self.assertEqual(Payment.objects.count(), 1)

    def test_refund_updates_existing_payment(self):
        paid = self.event()
        self.post(paid, **signed_headers(paid))
        refund = self.event("payment.refunded")
        self.post(refund, **signed_headers(refund))
        self.assertEqual(Payment.objects.get().status, Payment.Status.REFUNDED)

    def test_wrong_secret_is_rejected(self):
        body = self.event()
        resp = self.post(body, **signed_headers(body, secret="not-the-secret"))
        self.assertEqual(resp.status_code, 403)
        self.assertFalse(Payment.objects.exists())

    def test_stale_timestamp_is_rejected(self):
        body = self.event()
        resp = self.post(body, **signed_headers(body, timestamp=time.time() - 3600))
        self.assertEqual(resp.status_code, 403)

    def test_unsigned_request_is_rejected(self):
        self.assertEqual(self.post(self.event()).status_code, 403)

    def test_unknown_appointment_returns_400(self):
        body = json.dumps(
            {
                "type": "payment.succeeded",
                "data": {"id": "pay_x", "amount": 1, "currency": "usd", "metadata": {"appointment_id": "999999"}},
            }
        ).encode()
        resp = self.post(body, **signed_headers(body))
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(resp.json(), {"error": "unprocessable event"})

    @override_settings(DEBUG=True)
    def test_debug_mode_shows_error_detail(self):
        body = b"{not json"
        resp = self.post(body, **signed_headers(body))
        self.assertEqual(resp.status_code, 400)
        self.assertIn("JSONDecodeError", resp.json()["error"])
