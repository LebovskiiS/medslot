import logging

import requests
from django.conf import settings

logger = logging.getLogger(__name__)


def send(phone, text):
    """Send one SMS through the provider's REST API. Returns False when SMS is disabled."""
    if not settings.SMS_API_URL:
        logger.info("SMS disabled, skipping message to ...%s", phone[-4:])
        return False
    response = requests.post(
        settings.SMS_API_URL,
        json={"to": phone, "text": text},
        headers={"Authorization": f"Bearer {settings.SMS_API_TOKEN}"},
        timeout=10,
    )
    response.raise_for_status()
    return True
