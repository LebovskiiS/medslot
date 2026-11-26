from django.urls import path

from . import api, views

app_name = "appointments"

urlpatterns = [
    path("", views.my_appointments, name="my_appointments"),
    path("book/<int:slot_pk>/", views.book_slot, name="book_slot"),
    path("<int:pk>/cancel/", views.cancel_appointment, name="cancel"),
    path("cancel/<str:token>/", views.cancel_by_link, name="cancel_by_link"),
    path("staff/", views.staff_dashboard, name="staff_dashboard"),
    path("staff/search/", views.staff_search, name="staff_search"),
    path("staff/reports/", views.staff_reports, name="staff_reports"),
    path("staff/<int:pk>/status/", views.mark_status, name="mark_status"),
    path("api/doctors/<int:doctor_pk>/slots/", api.free_slots, name="api_free_slots"),
    path("api/<int:pk>/cancel/", api.cancel, name="api_cancel"),
]
