import hashlib
import hmac
import json
import logging
import time

from django.conf import settings
from django.http import HttpResponseForbidden, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from appointments.models import Appointment

from .services import handle_event

logger = logging.getLogger(__name__)


def _valid_signature(request):
    """Medpay signs "<timestamp>.<raw body>" with HMAC-SHA256 using our endpoint secret."""
    secret = settings.PAYMENT_WEBHOOK_SECRET
    timestamp = request.headers.get("X-Medpay-Timestamp", "")
    signature = request.headers.get("X-Medpay-Signature", "")
    if not secret or not timestamp.isdigit() or not signature:
        return False
    if abs(time.time() - int(timestamp)) > settings.PAYMENT_WEBHOOK_TOLERANCE_SECONDS:
        return False
    signed = timestamp.encode() + b"." + request.body
    expected = hmac.new(secret.encode(), signed, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


@csrf_exempt
@require_POST
def medpay_webhook(request):
    if not _valid_signature(request):
        logger.warning("Rejected Medpay webhook: bad or stale signature")
        return HttpResponseForbidden()
    try:
        event = json.loads(request.body)
        handle_event(event)
    except (ValueError, KeyError, Appointment.DoesNotExist) as exc:
        logger.warning("Unprocessable Medpay webhook: %r", exc)
        detail = repr(exc) if settings.DEBUG else "unprocessable event"
        return JsonResponse({"error": detail}, status=400)
    return JsonResponse({"received": True})
