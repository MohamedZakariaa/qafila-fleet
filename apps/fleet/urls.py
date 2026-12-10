"""Fleet URL routing."""

from django.urls import path

from apps.fleet.views import (
    fleet_export,
    fleet_import_template,
    fleet_list,
    truck_detail,
)

app_name = "fleet"

urlpatterns = [
    path("", fleet_list, name="list"),
    path("export/", fleet_export, name="export"),
    path("import-template/", fleet_import_template, name="import_template"),
    path("<int:truck_id>/", truck_detail, name="detail"),
]
