from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from clinics.models import StaffMembership

from .forms import PatientSignupForm


def register(request):
    if request.user.is_authenticated:
        return redirect("appointments:my_appointments")
    form = PatientSignupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Welcome to Medslot. Find a doctor to book your first visit.")
        return redirect("clinics:doctor_search")
    return render(request, "accounts/register.html", {"form": form})


@login_required
@require_POST
def switch_clinic(request, clinic_pk):
    """Reception staff working at several sites switch the active clinic here."""
    membership = get_object_or_404(StaffMembership, user=request.user, clinic_id=clinic_pk)
    request.session["clinic_id"] = membership.clinic_id
    next_url = request.GET.get("next", "")
    if url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return redirect(next_url)
    return redirect("appointments:staff_dashboard")
