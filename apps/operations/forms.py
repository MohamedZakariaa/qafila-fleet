"""Arabic-localized forms for Fuel, Odometer, Expense (5-Dept), and Revenue."""

from django import forms
from django.utils import timezone

from apps.fleet.models import Truck
from apps.operations.models import (
    CostBucket,
    Expense,
    FuelRecord,
    OdometerReading,
    RevenueEntry,
)


class _TenantTruckFormMixin:
    def _scope_trucks(self, company: object, *, required: bool = True) -> None:
        if company is not None and "truck" in self.fields:
            self.fields["truck"].queryset = Truck.objects.for_tenant(company)
            self.fields["truck"].empty_label = (
                "اختر الشاحنة" if required else "— على مستوى الأسطول بالكامل —"
            )
            self.fields["truck"].required = required


class FuelRecordForm(_TenantTruckFormMixin, forms.ModelForm):
    class Meta:
        model = FuelRecord
        fields = [
            "truck",
            "fill_date",
            "odometer_km",
            "liters",
            "amount",
            "fill_type",
            "vendor_name",
            "note",
            "attachment",
        ]
        widgets = {
            "fill_date": forms.DateInput(attrs={"type": "date"}),
            "vendor_name": forms.TextInput(attrs={"list": "vendor-list"}),
        }

    def __init__(self, *args: object, company: object = None, **kwargs: object) -> None:
        super().__init__(*args, **kwargs)
        self._scope_trucks(company)
        self.fields["fill_date"].initial = timezone.localdate()


class OdometerReadingForm(_TenantTruckFormMixin, forms.ModelForm):
    class Meta:
        model = OdometerReading
        fields = ["truck", "reading_date", "odometer_km", "note", "attachment"]
        widgets = {
            "reading_date": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args: object, company: object = None, **kwargs: object) -> None:
        super().__init__(*args, **kwargs)
        self._scope_trucks(company)
        self.fields["reading_date"].initial = timezone.localdate()


class ExpenseForm(_TenantTruckFormMixin, forms.ModelForm):
    class Meta:
        model = Expense
        fields = [
            "truck",
            "expense_date",
            "department",
            "sub_category",
            "cost_bucket",
            "entry_direction",
            "amount",
            "odometer_km",
            "vendor_name",
            "note",
            "attachment",
        ]
        labels = {
            "sub_category": "البند الفرعي / نوع الصيانة",
            "cost_bucket": "تصنيف البند (P&L)",
            "entry_direction": "نوع القيد (صرف / مرتجع مخازن)",
            "vendor_name": "الجهة / الورشة / المورد (اختياري)",
        }
        widgets = {
            "expense_date": forms.DateInput(attrs={"type": "date"}),
            "vendor_name": forms.TextInput(attrs={"list": "vendor-list"}),
        }

    def __init__(self, *args: object, company: object = None, **kwargs: object) -> None:
        super().__init__(*args, **kwargs)
        self._scope_trucks(company)
        self.fields["expense_date"].initial = timezone.localdate()
        self.fields["cost_bucket"].choices = CostBucket.choices


class RevenueEntryForm(_TenantTruckFormMixin, forms.ModelForm):
    class Meta:
        model = RevenueEntry
        fields = ["truck", "entry_date", "amount", "note"]
        widgets = {
            "entry_date": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args: object, company: object = None, **kwargs: object) -> None:
        super().__init__(*args, **kwargs)
        self._scope_trucks(company, required=False)
        self.fields["entry_date"].initial = timezone.localdate()
