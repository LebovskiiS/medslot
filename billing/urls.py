from django.urls import path

from . import views

app_name = "billing"

urlpatterns = [
    path("webhooks/medpay/", views.medpay_webhook, name="medpay_webhook"),
]
