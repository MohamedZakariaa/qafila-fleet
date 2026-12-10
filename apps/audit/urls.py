"""Audit URL routing."""

from django.urls import path

from apps.audit.views import audit_log_export, audit_log_list

app_name = "audit"

urlpatterns = [
    path("", audit_log_list, name="list"),
    path("export/", audit_log_export, name="export"),
]
