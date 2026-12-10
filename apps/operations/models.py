"""Append-only operational, expense, and revenue event models."""

from django.db import models

from apps.core.models import AppendOnlyEventModel
from apps.fleet.models import Truck


class Department(models.TextChoices):
    LICENSING = "licensing", "إدارة التراخيص"
    WAREHOUSE = "warehouse", "المخازن"
    MAINTENANCE = "maintenance", "الصيانة"
    OPERATIONS = "operations", "فريق الحركة"
    SUPERVISION = "supervision", "فريق الإشراف"


class CostBucket(models.TextChoices):
    OC_FUEL = "oc_fuel", "سولار ووقود"
    OC_SALARIES = "oc_salaries", "مرتبات وبدلات"
    OC_TRANSPORT = "oc_transport", "مصاريف حركة وتشغيل وإشراف"
    MAINTENANCE = "maintenance", "صيانة وقطع غيار"
    LICENSING = "licensing", "تراخيص وتجديدات"


class EntryDirection(models.TextChoices):
    EXPENSE = "expense", "صرف"
    RETURN = "return", "مرتجع مخازن"


class SubCategory(models.TextChoices):
    # المخازن
    WAREHOUSE_ISSUE = "warehouse_issue", "صرف مخازن"
    WAREHOUSE_RETURN = "warehouse_return", "مرتجع مخازن"
    WAREHOUSE_OPS = "warehouse_ops", "مصاريف تشغيل"
    # فريق الحركة
    OPS_ROUTES = "ops_routes", "خطوط السير"
    OPS_EXPENSES = "ops_expenses", "مصاريف الحركة"
    # فريق الإشراف
    SUP_PREP = "sup_prep", "تجهيز العربية"
    SUP_STATUS = "sup_status", "حالة العربية"
    SUP_RESCUE = "sup_rescue", "إنقاذ العربية"
    # الصيانة
    MAINT_TIRES = "maint_tires", "صيانة كاوتش"
    MAINT_PERIODIC = "maint_periodic", "صيانة دورية"
    MAINT_OIL = "maint_oil", "تغيير زيت"
    # التراخيص
    LIC_RENEWAL = "lic_renewal", "تراخيص وتجديدات"


class OdometerReading(AppendOnlyEventModel):
    """Daily/periodic odometer reading for a truck."""

    truck = models.ForeignKey(
        Truck,
        verbose_name="الشاحنة",
        on_delete=models.PROTECT,
        related_name="odometer_readings",
    )
    reading_date = models.DateField("تاريخ القراءة", db_index=True)
    odometer_km = models.PositiveIntegerField("قراءة العداد (كم)")
    note = models.CharField("ملاحظات", max_length=255, blank=True)
    attachment = models.FileField(
        "المرفق",
        upload_to="attachments/odometer/%Y/%m/",
        blank=True,
        null=True,
    )

    class Meta:
        verbose_name = "قراءة عداد"
        verbose_name_plural = "قراءات العداد"
        ordering = ["-reading_date", "-id"]
        indexes = [
            models.Index(fields=["company", "status", "reading_date"]),
        ]

    def __str__(self) -> str:
        return f"{self.truck.code} — {self.odometer_km} كم"


class FuelRecord(AppendOnlyEventModel):
    """Fuel fill event (full or partial) for a truck."""

    class FillType(models.TextChoices):
        FULL = "full", "كاملة"
        PARTIAL = "partial", "جزئية"

    truck = models.ForeignKey(
        Truck,
        verbose_name="الشاحنة",
        on_delete=models.PROTECT,
        related_name="fuel_records",
    )
    fill_date = models.DateField("تاريخ التفويلة", db_index=True)
    odometer_km = models.PositiveIntegerField("قراءة العداد (كم)")
    liters = models.DecimalField("كمية الوقود (لتر)", max_digits=8, decimal_places=2)
    amount = models.DecimalField("القيمة (ج.م)", max_digits=10, decimal_places=2)
    fill_type = models.CharField(
        "نوع التفويلة",
        max_length=10,
        choices=FillType.choices,
        default=FillType.FULL,
    )
    vendor_name = models.CharField("المحطة / الجهة", max_length=150, blank=True, db_index=True)
    note = models.CharField("ملاحظات", max_length=255, blank=True)
    attachment = models.FileField(
        "المرفق",
        upload_to="attachments/fuel/%Y/%m/",
        blank=True,
        null=True,
    )

    class Meta:
        verbose_name = "تفويلة وقود"
        verbose_name_plural = "سجلات الوقود"
        ordering = ["-fill_date", "-id"]
        indexes = [
            models.Index(fields=["company", "status", "fill_date"]),
        ]

    def __str__(self) -> str:
        return f"{self.truck.code} — {self.liters} لتر"


class Expense(AppendOnlyEventModel):
    """Operational expense or warehouse return event (no contract_vehicle_id stored here)."""

    class Category(models.TextChoices):
        MAINTENANCE = "maintenance", "صيانة"
        TIRES = "tires", "كاوتش"
        EMERGENCY_REPAIR = "emergency_repair", "إصلاح طارئ"
        OTHER = "other", "أخرى"

    truck = models.ForeignKey(
        Truck,
        verbose_name="الشاحنة",
        on_delete=models.PROTECT,
        related_name="expenses",
    )
    expense_date = models.DateField("تاريخ المصروف", db_index=True)
    department = models.CharField(
        "الإدارة",
        max_length=20,
        choices=Department.choices,
        default=Department.MAINTENANCE,
        db_index=True,
    )
    sub_category = models.CharField(
        "البند الفرعي / نوع الصيانة",
        max_length=25,
        choices=SubCategory.choices,
        default=SubCategory.MAINT_PERIODIC,
        db_index=True,
    )
    cost_bucket = models.CharField(
        "بند التكلفة (P&L)",
        max_length=20,
        choices=CostBucket.choices,
        default=CostBucket.MAINTENANCE,
        db_index=True,
    )
    entry_direction = models.CharField(
        "اتجاه الحركة",
        max_length=15,
        choices=EntryDirection.choices,
        default=EntryDirection.EXPENSE,
        db_index=True,
    )
    category = models.CharField(
        "نوع المصروف",
        max_length=20,
        choices=Category.choices,
        default=Category.MAINTENANCE,
        db_index=True,
    )
    amount = models.DecimalField("القيمة (ج.م)", max_digits=10, decimal_places=2)
    odometer_km = models.PositiveIntegerField("قراءة العداد (اختياري)", null=True, blank=True)
    vendor_name = models.CharField(
        "الجهة / الورشة / المورد", max_length=150, blank=True, db_index=True
    )
    note = models.CharField("ملاحظات", max_length=255, blank=True)
    attachment = models.FileField(
        "المرفق",
        upload_to="attachments/expenses/%Y/%m/",
        blank=True,
        null=True,
    )

    class Meta:
        verbose_name = "مصروف"
        verbose_name_plural = "المصروفات"
        ordering = ["-expense_date", "-id"]
        indexes = [
            models.Index(fields=["company", "status", "expense_date"]),
        ]

    def __str__(self) -> str:
        return f"{self.truck.code} — {self.get_department_display()} ({self.amount})"


class RevenueEntry(AppendOnlyEventModel):
    """Lightweight manual revenue entry (V1 only) for P&L control ratios."""

    truck = models.ForeignKey(
        Truck,
        verbose_name="الشاحنة (اختياري)",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="revenue_entries",
    )
    period_month = models.DateField("شهر الفترة", db_index=True)
    entry_date = models.DateField("تاريخ الإدخال", db_index=True)
    amount = models.DecimalField("الإيراد (ج.م)", max_digits=12, decimal_places=2)
    note = models.CharField("ملاحظات", max_length=255, blank=True)

    class Meta:
        verbose_name = "إيراد"
        verbose_name_plural = "الإيرادات"
        ordering = ["-entry_date", "-id"]
        indexes = [
            models.Index(fields=["company", "status", "entry_date"]),
        ]

    def __str__(self) -> str:
        target = self.truck.code if self.truck_id else "الأسطول بالكامل"
        return f"{target} — {self.amount} ج.م ({self.period_month:%Y-%m})"
