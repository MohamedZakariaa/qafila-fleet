"""Preventive maintenance record model (append-only, tenant-scoped)."""

from django.db import models

from apps.core.models import AppendOnlyEventModel, TenantScopedModel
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
        indexes = [
            models.Index(fields=["company", "status", "service_date"]),
        ]

    def __str__(self) -> str:
        return f"{self.truck.code} — {self.service_type} ({self.service_date})"


class MaintenancePlan(TenantScopedModel):
    """Preventive maintenance interval plan per truck and service type."""

    truck = models.ForeignKey(
        Truck,
        verbose_name="الشاحنة",
        on_delete=models.PROTECT,
        related_name="maintenance_plans",
    )
    service_type = models.CharField(
        "نوع الصيانة",
        max_length=120,
        choices=MaintenanceRecord.ServiceType.choices,
        default=MaintenanceRecord.ServiceType.PERIODIC,
    )
    interval_km = models.PositiveIntegerField("كل كم (كم)", default=10000)
    last_service_odometer = models.PositiveIntegerField("آخر تنفيذ عند عداد (كم)", default=0)
    is_active = models.BooleanField("نشطة", default=True, db_index=True)

    class Meta:
        verbose_name = "خطة صيانة"
        verbose_name_plural = "خطط الصيانة"
        ordering = ["truck__code", "service_type"]

    def __str__(self) -> str:
        return f"{self.truck.code} — {self.service_type} (كل {self.interval_km:,} كم)"

    @property
    def next_due_odometer(self) -> int:
        return self.last_service_odometer + self.interval_km

    @property
    def remaining_km(self) -> int:
        return self.next_due_odometer - (self.truck.current_odometer or 0)

    def plan_status(self, warning_buffer_km: int = 1000) -> str:
        """Return 'overdue', 'due_soon', or 'ok'."""
        rem = self.remaining_km
        if rem < 0:
            return "overdue"
        if rem <= warning_buffer_km:
            return "due_soon"
        return "ok"
