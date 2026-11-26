from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

from clinics.models import StaffMembership


def clinic_staff_required(view):
    """Let clinic staff through and attach the active clinic as `request.clinic`.

    Staff who work at several clinics pick one with accounts:switch_clinic;
    the choice is kept in the session.
    """

    @login_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        memberships = StaffMembership.objects.filter(user=request.user).select_related("clinic")
        membership = None
        clinic_id = request.session.get("clinic_id")
        if clinic_id:
            membership = memberships.filter(clinic_id=clinic_id).first()
        if membership is None:
            membership = memberships.order_by("clinic__name").first()
        if membership is None:
            raise PermissionDenied
        request.clinic = membership.clinic
        request.staff_role = membership.role
        return view(request, *args, **kwargs)

    return wrapper
