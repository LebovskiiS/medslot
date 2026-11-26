"""Settings for `manage.py test` and CI."""
from .base import *  # noqa: F401,F403

SECRET_KEY = "insecure-test-only-key"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}

# Real hashers make the suite several times slower.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
PAYMENT_WEBHOOK_SECRET = "test-webhook-secret"
SMS_API_URL = ""
SITE_URL = "https://medslot.test"
