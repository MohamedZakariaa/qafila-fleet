"""Core URL routing."""

from django.urls import path

from apps.core.views import (
    daily_report_view,
    dashboard_redirect,
    data_quality_view,
    health_check,
    load_demo_view,
    management_export,
    management_home,
    operations_home,
    toggle_language,
)

app_name = "core"

urlpatterns = [
    path("health/", health_check, name="health"),
    path("lang/toggle/", toggle_language, name="toggle_language"),
    path("", dashboard_redirect, name="dashboard"),
    path("operations/", operations_home, name="operations_home"),
    path("management/", management_home, name="management_home"),
    path("management/demo/", load_demo_view, name="load_demo"),
    path("management/export/", management_export, name="management_export"),
    path("quality/", data_quality_view, name="data_quality"),
    path("reports/daily/", daily_report_view, name="daily_report"),
]
