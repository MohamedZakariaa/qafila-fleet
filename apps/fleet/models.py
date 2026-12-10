"""Truck/Trailer and Driver models (tenant-scoped)."""

from datetime import date, timedelta
from decimal import Decimal

from django.db import models
from django.utils import timezone

from apps.core.models import TenantScopedModel


class Driver(TenantScopedModel):
    """Fleet driver belonging to a single tenant company."""

    name = models.CharField("اسم السائق", max_length=150)
    phone = models.CharField("رقم الهاتف", max_length=30, blank=True)
    license_number = models.CharField("رقم الرخصة", max_length=60, blank=True)
    is_active = models.BooleanField("نشط", default=True, db_index=True)

    class Meta:
        verbose_name = "سائق"
        verbose_name_plural = "السائقون"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Truck(TenantScopedModel):
    """Heavy fleet unit (tractor truck or trailer) belonging to a single tenant company."""

    class UnitType(models.TextChoices):
        TRUCK = "truck", "شاحنة (جرار)"
        TRAILER = "trailer", "مقطورة"

    class Status(models.TextChoices):
        ACTIVE = "ok", "نشطة"
        FOLLOWUP = "warn", "تحتاج متابعة"
        ACTION = "bad", "تحتاج تدخلًا"

    unit_type = models.CharField(
        "نوع الوحدة",
        max_length=15,
        choices=UnitType.choices,
        default=UnitType.TRUCK,
        db_index=True,
    )
    code = models.CharField("كود الوحدة", max_length=30, db_index=True)
    plate_number = models.CharField("رقم اللوحة", max_length=40)
    model_name = models.CharField("الموديل", max_length=100)
    driver = models.ForeignKey(
        Driver,
        verbose_name="السائق",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="trucks",
    )
    tank_capacity_liters = models.PositiveIntegerField(
        "سعة الخزان (لتر)", null=True, blank=True, default=600
    )
    usual_km_per_liter = models.DecimalField(
        "معدل الاستهلاك المعتاد (كم/لتر)",
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        default=Decimal("2.80"),
    )
    current_odometer = models.PositiveIntegerField(
        "قراءة العداد الحالية (كم)", null=True, blank=True, default=0
    )
    next_service_odometer = models.PositiveIntegerField(
        "موعد الصيانة القادمة (كم)", null=True, blank=True, default=10000
    )
    license_expiry_date = models.DateField(
        "تاريخ انتهاء الترخيص", null=True, blank=True, db_index=True
    )
    insurance_expiry_date = models.DateField(
        "تاريخ انتهاء التأمين", null=True, blank=True, db_index=True
    )
    insurance_company = models.CharField("شركة التأمين", max_length=120, blank=True)
    status = models.CharField(
        "الحالة",
        max_length=10,
        choices=Status.choices,
        default=Status.ACTIVE,
        db_index=True,
    )

    class Meta:
        verbose_name = "شاحنة / مقطورة"
        verbose_name_plural = "الشاحنات والمقطورات"
        ordering = ["code"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "code"],
                name="uniq_truck_code_per_company",
            )
        ]

    def __str__(self) -> str:
        return f"{self.code} — {self.plate_number}"

    @property
    def is_trailer(self) -> bool:
        return self.unit_type == self.UnitType.TRAILER

    @property
    def remaining_service_km(self) -> int | None:
        if self.is_trailer or self.next_service_odometer is None or self.current_odometer is None:
            return None
        return self.next_service_odometer - self.current_odometer

    @property
    def computed_status(self) -> str:
        rem = self.remaining_service_km
        if rem is not None:
            if rem < 0:
                return self.Status.ACTION
            if rem < 1500:
                return self.Status.FOLLOWUP
        return self.status

    def document_expiry_state(
        self, warning_days: int = 30, today: date | None = None
    ) -> str | None:
        """Return 'expired', 'expiring', or None based on license/insurance dates."""
        ref = today or timezone.localdate()
        warn_cutoff = ref + timedelta(days=warning_days)
        dates = [d for d in (self.license_expiry_date, self.insurance_expiry_date) if d is not None]
        if not dates:
            return None
        if any(d < ref for d in dates):
            return "expired"
        if any(d <= warn_cutoff for d in dates):
            return "expiring"
        return None
