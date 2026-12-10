"""Preventive maintenance record model (append-only, tenant-scoped)."""

from django.db import models

from apps.core.models import AppendOnlyEventModel
from apps.fleet.models import Truck


class MaintenanceRecord(AppendOnlyEventModel):
    """Completed preventive maintenance service event for a truck."""

    class ServiceType(models.TextChoices):
        PERIODIC = "صيانة دورية", "صيانة دورية"
        OIL_CHANGE = "تغيير زيت", "تغيير زيت"
        TIRES = "صيانة كاوتش", "صيانة كاوتش"

    truck = models.ForeignKey(
        Truck,
        verbose_name="الشاحنة",
        on_delete=models.PROTECT,
        related_name="maintenance_records",
    )
    service_date = models.DateField("تاريخ الصيانة", db_index=True)
    odometer_km = models.PositiveIntegerField("قراءة العداد عند الصيانة (كم)")
    service_type = models.CharField(
        "نوع الصيانة",
        max_length=120,
        choices=ServiceType.choices,
        default=ServiceType.PERIODIC,
    )
    cost_amount = models.DecimalField("التكلفة (ج.م)", max_digits=10, decimal_places=2, default=0)
    next_due_odometer = models.PositiveIntegerField("الموعد القادم (كم)")
    note = models.CharField("ملاحظات", max_length=255, blank=True)

    class Meta:
        verbose_name = "سجل صيانة"
        verbose_name_plural = "سجلات الصيانة"
        ordering = ["-service_date", "-id"]

    def __str__(self) -> str:
        return f"{self.truck.code} — {self.service_type} ({self.service_date})"
