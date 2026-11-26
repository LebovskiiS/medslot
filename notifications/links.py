from django.core import signing

CANCEL_SALT = "medslot.appointments.cancel"


def make_cancel_token(appointment):
    return signing.dumps({"a": appointment.pk}, salt=CANCEL_SALT, compress=True)


def read_cancel_token(token, max_age):
    """Return the appointment id. Raises signing.BadSignature (or SignatureExpired)."""
    return signing.loads(token, salt=CANCEL_SALT, max_age=max_age)["a"]
