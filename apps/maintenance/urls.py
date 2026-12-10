"""Maintenance URL routing."""

from django.urls import path

from apps.maintenance.views import maintenance_export, maintenance_list

app_name = "maintenance"

urlpatterns = [
    path("", maintenance_list, name="list"),
    path("export/", maintenance_export, name="export"),
]
