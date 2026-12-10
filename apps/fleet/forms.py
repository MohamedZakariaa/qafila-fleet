"""Arabic-localized forms for Trucks, Trailers, and Drivers."""

from django import forms

from apps.fleet.models import Driver, Truck


class DriverForm(forms.ModelForm):
    class Meta:
        model = Driver
        fields = ["name", "phone", "license_number"]
        labels = {
            "name": "اسم السائق",
            "phone": "رقم الهاتف",
            "license_number": "رقم الرخصة",
        }


class _BaseTruckForm(forms.ModelForm):
    def _configure_fields(self, company: object) -> None:
        if company is not None:
            self.fields["driver"].queryset = Driver.objects.for_tenant(company).filter(
                is_active=True
            )
        self.fields["driver"].empty_label = "— بدون سائق محدد —"
        for opt_field in (
            "tank_capacity_liters",
            "usual_km_per_liter",
            "current_odometer",
            "next_service_odometer",
            "license_expiry_date",
            "insurance_expiry_date",
            "insurance_company",
        ):
            if opt_field in self.fields:
                self.fields[opt_field].required = False


class TruckForm(_BaseTruckForm):
    class Meta:
        model = Truck
        fields = [
            "unit_type",
            "code",
            "plate_number",
            "model_name",
            "driver",
            "tank_capacity_liters",
            "usual_km_per_liter",
            "current_odometer",
            "next_service_odometer",
            "license_expiry_date",
            "insurance_expiry_date",
            "insurance_company",
        ]
        widgets = {
            "license_expiry_date": forms.DateInput(attrs={"type": "date"}),
            "insurance_expiry_date": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args: object, company: object = None, **kwargs: object) -> None:
        super().__init__(*args, **kwargs)
        self._configure_fields(company)


class TruckUpdateForm(_BaseTruckForm):
    class Meta:
        model = Truck
        fields = [
            "unit_type",
            "plate_number",
            "model_name",
            "driver",
            "tank_capacity_liters",
            "usual_km_per_liter",
            "next_service_odometer",
            "license_expiry_date",
            "insurance_expiry_date",
            "insurance_company",
            "status",
        ]
        widgets = {
            "license_expiry_date": forms.DateInput(attrs={"type": "date"}),
            "insurance_expiry_date": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args: object, company: object = None, **kwargs: object) -> None:
        super().__init__(*args, **kwargs)
        self._configure_fields(company)
