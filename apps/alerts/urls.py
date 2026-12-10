"""Alerts URL routing."""

from django.urls import path

from apps.alerts.views import action_center

app_name = "alerts"

urlpatterns = [
    path("", action_center, name="center"),
]
