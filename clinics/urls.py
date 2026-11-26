from django.urls import path

from . import views

app_name = "clinics"

urlpatterns = [
    path("", views.doctor_search, name="doctor_search"),
    path("doctors/<int:pk>/", views.doctor_detail, name="doctor_detail"),
]
