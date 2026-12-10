"""Arabic-localized Maintenance form."""

from django import forms
from django.utils import timezone

from apps.fleet.models import Truck
from apps.maintenance.models import MaintenancePlan, MaintenanceRecord


class MaintenancePlanForm(forms.ModelForm):
    class Meta:
        model = MaintenancePlan
        fields = ["truck", "service_type", "interval_km", "last_service_odometer"]

    def __init__(self, *args: object, company: object = None, **kwargs: object) -> None:
        super().__init__(*args, **kwargs)
        if company is not None:
            self.fields["truck"].queryset = Truck.objects.for_tenant(company).filter(
                unit_type=Truck.UnitType.TRUCK
            )
        self.fields["truck"].empty_label = "اختر الشاحنة"


class MaintenanceForm(forms.ModelForm):
    class Meta:
        model = MaintenanceRecord
        fields = [
            "truck",
            "service_date",
            "odometer_km",
            "service_type",
            "cost_amount",
            "next_due_odometer",
            "note",
        ]
        widgets = {
            "service_date": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args: object, company: object = None, **kwargs: object) -> None:
        super().__init__(*args, **kwargs)
        if company is not None:
            self.fields["truck"].queryset = Truck.objects.for_tenant(company)
        self.fields["truck"].empty_label = "اختر الشاحنة"
        self.fields["service_date"].initial = timezone.localdate()
        self.fields["next_due_odometer"].required = False
