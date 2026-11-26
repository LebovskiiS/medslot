"""Local development settings. Never point production at this module."""
from .base import *  # noqa: F401,F403
from .base import BASE_DIR

DEBUG = True
SECRET_KEY = "django-insecure-k3v!q8m#2x@p7w$z5r^t1y&u0i(o9e)a4s6d8f-local-only"
ALLOWED_HOSTS = ["localhost", "127.0.0.1"]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
PAYMENT_WEBHOOK_SECRET = "dev-webhook-secret"
