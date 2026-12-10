# 04 — تطبيقات التشغيل (`fleet`, `operations`, `maintenance`)

يحتوي على الكود الكامل وشرح كل ملف في تطبيقات الشاحنات والسائقين، الحركات والمراجعة، والصيانة الدورية.

---
## `apps/fleet/__init__.py`

**الشرح:** تطبيق الأسطول (`apps.fleet`).

```python
"""Fleet domain app (Trucks and Drivers)."""
```

---
## `apps/fleet/apps.py`

**الشرح:** إعدادات تطبيق `FleetConfig`.

```python
from django.apps import AppConfig


class FleetConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.fleet"
    verbose_name = "الأسطول والشاحنات"
```

---
## `apps/fleet/models.py`

**الشرح:** نموذجا `Driver` و`Truck` (مع سعة الخزان، الاستهلاك المعتاد، العداد الحالي، موعد الصيانة القادمة، وحساب الحالة `computed_status`).

```python
"""Truck and Driver models (tenant-scoped)."""

from decimal import Decimal

from django.db import models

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
    """Heavy truck asset belonging to a single tenant company."""

    class Status(models.TextChoices):
        ACTIVE = "ok", "نشطة"
        FOLLOWUP = "warn", "تحتاج متابعة"
        ACTION = "bad", "تحتاج تدخلًا"

    code = models.CharField("كود الشاحنة", max_length=30, db_index=True)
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
    tank_capacity_liters = models.PositiveIntegerField("سعة الخزان (لتر)", default=600)
    usual_km_per_liter = models.DecimalField(
        "معدل الاستهلاك المعتاد (كم/لتر)",
        max_digits=5,
        decimal_places=2,
        default=Decimal("2.80"),
    )
    current_odometer = models.PositiveIntegerField("قراءة العداد الحالية (كم)", default=0)
    next_service_odometer = models.PositiveIntegerField("موعد الصيانة القادمة (كم)", default=10000)
    status = models.CharField(
        "الحالة",
        max_length=10,
        choices=Status.choices,
        default=Status.ACTIVE,
        db_index=True,
    )

    class Meta:
        verbose_name = "شاحنة"
        verbose_name_plural = "الشاحنات"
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
    def remaining_service_km(self) -> int:
        return self.next_service_odometer - self.current_odometer

    @property
    def computed_status(self) -> str:
        if self.remaining_service_km < 0:
            return self.Status.ACTION
        if self.remaining_service_km < 1500:
            return self.Status.FOLLOWUP
        return self.status
```

---
## `apps/fleet/services.py`

**الشرح:** خدمات `create_driver()` و`create_truck()` مع فحص الصلاحيات والعزل وتسجيل `AuditLog`.

```python
"""Service layer for Truck and Driver creation."""

from decimal import Decimal

from django.db import transaction

from apps.accounts.models import User, UserRole
from apps.audit.services import log_action
from apps.core.permissions import assert_user_role
from apps.fleet.models import Driver, Truck
from apps.tenants.models import Company


@transaction.atomic
def create_driver(
    *,
    company: Company,
    actor: User,
    name: str,
    phone: str = "",
    license_number: str = "",
) -> Driver:
    """Create a driver scoped to `company` and record an AuditLog entry."""
    assert_user_role(
        actor,
        [UserRole.DATA_ENTRY, UserRole.REVIEWER, UserRole.OWNER],
        company=company,
    )
    driver = Driver.unscoped_objects.create(
        company=company,
        name=name.strip(),
        phone=phone.strip(),
        license_number=license_number.strip(),
    )
    log_action(
        company=company,
        actor=actor,
        action="driver.created",
        entity_type="Driver",
        entity_id=str(driver.pk),
        new_values={"name": driver.name, "phone": driver.phone},
        reason="إضافة سائق جديد",
    )
    return driver


@transaction.atomic
def create_truck(
    *,
    company: Company,
    actor: User,
    code: str,
    plate_number: str,
    model_name: str,
    driver: Driver | None = None,
    tank_capacity_liters: int = 600,
    usual_km_per_liter: Decimal = Decimal("2.80"),
    current_odometer: int = 0,
    next_service_odometer: int = 10000,
) -> Truck:
    """Create a truck scoped to `company` and record an AuditLog entry."""
    assert_user_role(
        actor,
        [UserRole.DATA_ENTRY, UserRole.REVIEWER, UserRole.OWNER],
        company=company,
    )
    if driver is not None and driver.company_id != company.pk:
        raise ValueError("السائق المحدد لا ينتمي لنفس الشركة.")

    truck = Truck.unscoped_objects.create(
        company=company,
        code=code.strip().upper(),
        plate_number=plate_number.strip(),
        model_name=model_name.strip(),
        driver=driver,
        tank_capacity_liters=tank_capacity_liters,
        usual_km_per_liter=usual_km_per_liter,
        current_odometer=current_odometer,
        next_service_odometer=next_service_odometer,
    )
    log_action(
        company=company,
        actor=actor,
        action="truck.created",
        entity_type="Truck",
        entity_id=str(truck.pk),
        new_values={
            "code": truck.code,
            "plate_number": truck.plate_number,
            "current_odometer": truck.current_odometer,
        },
        reason="إضافة شاحنة جديدة للأسطول",
    )
    return truck
```

---
## `apps/fleet/forms.py`

**الشرح:** نماذج `DriverForm` و`TruckForm` (يقوم `TruckForm` بعزل قائمة السائقين حسب الشركة).

```python
"""Arabic-localized forms for Trucks and Drivers."""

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


class TruckForm(forms.ModelForm):
    class Meta:
        model = Truck
        fields = [
            "code",
            "plate_number",
            "model_name",
            "driver",
            "tank_capacity_liters",
            "usual_km_per_liter",
            "current_odometer",
            "next_service_odometer",
        ]

    def __init__(self, *args: object, company: object = None, **kwargs: object) -> None:
        super().__init__(*args, **kwargs)
        if company is not None:
            self.fields["driver"].queryset = Driver.objects.for_tenant(company).filter(
                is_active=True
            )
        self.fields["driver"].empty_label = "— بدون سائق محدد —"
```

---
## `apps/fleet/views.py`

**الشرح:** عروض `fleet_list` (عرض وبحث وإضافة شاحنة/سائق) و`fleet_export` (تصدير Excel).

```python
"""Fleet views: Truck & Driver list and creation forms."""

from django.contrib import messages
from django.db.models import Q
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render

from apps.accounts.models import UserRole
from apps.core.context_processors import get_ui_lang
from apps.core.exports import build_xlsx_response
from apps.core.permissions import require_roles
from apps.fleet.forms import DriverForm, TruckForm
from apps.fleet.models import Driver, Truck
from apps.fleet.services import create_driver, create_truck


@require_roles(UserRole.DATA_ENTRY, UserRole.REVIEWER, UserRole.OWNER)
def fleet_list(request: HttpRequest) -> HttpResponse:
    """Display tenant trucks and handle new Truck / Driver creation forms."""
    truck_form = TruckForm(company=request.tenant)
    driver_form = DriverForm()

    if request.method == "POST":
        action = request.POST.get("form_action")
        if action == "create_driver":
            driver_form = DriverForm(request.POST)
            if driver_form.is_valid():
                driver = create_driver(
                    company=request.tenant,
                    actor=request.user,
                    **driver_form.cleaned_data,
                )
                messages.success(request, f"تمت إضافة السائق: {driver.name}")
                return redirect("fleet:list")
        else:
            truck_form = TruckForm(request.POST, company=request.tenant)
            if truck_form.is_valid():
                truck = create_truck(
                    company=request.tenant,
                    actor=request.user,
                    **truck_form.cleaned_data,
                )
                messages.success(request, f"تمت إضافة الشاحنة: {truck.code}")
                return redirect("fleet:list")

    trucks = Truck.objects.for_tenant(request.tenant).select_related("driver")
    q = request.GET.get("q", "").strip()
    if q:
        trucks = trucks.filter(
            Q(code__icontains=q)
            | Q(plate_number__icontains=q)
            | Q(model_name__icontains=q)
            | Q(driver__name__icontains=q)
        )
    status_filter = request.GET.get("status", "all")
    if status_filter in (Truck.Status.ACTIVE, Truck.Status.FOLLOWUP, Truck.Status.ACTION):
        trucks = trucks.filter(status=status_filter)

    drivers = Driver.objects.for_tenant(request.tenant)

    return render(
        request,
        "fleet/fleet_list.html",
        {
            "active_nav": "fleet",
            "trucks": trucks,
            "drivers": drivers,
            "truck_form": truck_form,
            "driver_form": driver_form,
            "q": q,
            "status_filter": status_filter,
        },
    )


@require_roles(UserRole.DATA_ENTRY, UserRole.REVIEWER, UserRole.OWNER)
def fleet_export(request: HttpRequest) -> HttpResponse:
    """Export tenant trucks to Excel (.xlsx)."""
    is_en = get_ui_lang(request) == "en"
    trucks = Truck.objects.for_tenant(request.tenant).select_related("driver")
    headers = (
        ["Code", "Plate", "Model", "Driver", "Odometer (km)", "Usual km/L", "Next Service (km)"]
        if is_en
        else [
            "الكود",
            "اللوحة",
            "الموديل",
            "السائق",
            "العداد (كم)",
            "كم/لتر المعتاد",
            "الصيانة القادمة",
        ]
    )
    rows = [
        [
            t.code,
            t.plate_number,
            t.model_name,
            t.driver.name if t.driver else "",
            t.current_odometer,
            float(t.usual_km_per_liter),
            t.next_service_odometer,
        ]
        for t in trucks
    ]
    return build_xlsx_response(
        filename=f"fleet-trucks-{request.tenant.slug}.xlsx",
        sheets=[("Trucks" if is_en else "الشاحنات", headers, rows)],
        rtl=not is_en,
    )
```

---
## `apps/fleet/urls.py`

**الشرح:** مسارات `/fleet/` و`/fleet/export/`.

```python
"""Fleet URL routing."""

from django.urls import path

from apps.fleet.views import fleet_export, fleet_list

app_name = "fleet"

urlpatterns = [
    path("", fleet_list, name="list"),
    path("export/", fleet_export, name="export"),
]
```

---
## `apps/fleet/admin.py`

**الشرح:** تسجيل `Driver` و`Truck` في Django Admin.

```python
from django.contrib import admin

from apps.fleet.models import Driver, Truck


@admin.register(Driver)
class DriverAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "company", "is_active")
    list_filter = ("company", "is_active")
    search_fields = ("name", "phone")


@admin.register(Truck)
class TruckAdmin(admin.ModelAdmin):
    list_display = ("code", "plate_number", "model_name", "driver", "current_odometer", "company")
    list_filter = ("company", "status")
    search_fields = ("code", "plate_number", "model_name")
```

---
## `apps/operations/__init__.py`

**الشرح:** تطبيق الحركات التشغيلية والمالية (`apps.operations`).

```python
"""Operations domain app (Fuel, Odometer, Expense entries & review workflow)."""
```

---
## `apps/operations/apps.py`

**الشرح:** إعدادات تطبيق `OperationsConfig`.

```python
from django.apps import AppConfig


class OperationsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.operations"
    verbose_name = "الحركات التشغيلية"
```

---
## `apps/operations/models.py`

**الشرح:** نماذج الأحداث غير القابلة للحذف: `OdometerReading`، `FuelRecord`، و`Expense` (تاريخ، فئة، مبلغ، مرفق، بدون `contract_vehicle_id`).

```python
"""Append-only operational and financial event models."""

from django.db import models

from apps.core.models import AppendOnlyEventModel
from apps.fleet.models import Truck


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

    def __str__(self) -> str:
        return f"{self.truck.code} — {self.liters} لتر"


class Expense(AppendOnlyEventModel):
    """Operational expense event (no contract_vehicle_id stored here)."""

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
    category = models.CharField(
        "نوع المصروف",
        max_length=20,
        choices=Category.choices,
        default=Category.MAINTENANCE,
        db_index=True,
    )
    amount = models.DecimalField("القيمة (ج.م)", max_digits=10, decimal_places=2)
    odometer_km = models.PositiveIntegerField("قراءة العداد (اختياري)", null=True, blank=True)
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

    def __str__(self) -> str:
        return f"{self.truck.code} — {self.get_category_display()} ({self.amount})"
```

---
## `apps/operations/services.py`

**الشرح:** خدمات `create_fuel_record()`، `create_odometer_reading()`، `create_expense()`، `approve_entry()` (يحدّث عداد الشاحنة)، و`reverse_entry()` (بسبب إلزامي).

```python
"""Service layer for creating, approving, and reversing operational events."""

from datetime import date
from decimal import Decimal
from typing import Any

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User, UserRole
from apps.audit.services import log_action
from apps.core.models import AppendOnlyEventModel
from apps.core.permissions import assert_user_role
from apps.fleet.models import Truck
from apps.operations.models import Expense, FuelRecord, OdometerReading
from apps.tenants.models import Company

ENTRY_MODEL_MAP: dict[str, type[AppendOnlyEventModel]] = {
    "fuel": FuelRecord,
    "odo": OdometerReading,
    "exp": Expense,
}


def _validate_truck_tenant(truck: Truck, company: Company) -> None:
    if truck.company_id != company.pk:
        raise ValueError("الشاحنة المحددة لا تنتمي لنفس الشركة.")


@transaction.atomic
def create_fuel_record(
    *,
    company: Company,
    actor: User,
    truck: Truck,
    fill_date: date,
    odometer_km: int,
    liters: Decimal,
    amount: Decimal,
    fill_type: str = FuelRecord.FillType.FULL,
    note: str = "",
    attachment: Any = None,
) -> FuelRecord:
    """Create a draft FuelRecord with odometer and tank-capacity validation."""
    assert_user_role(
        actor,
        [UserRole.DATA_ENTRY, UserRole.REVIEWER, UserRole.OWNER],
        company=company,
    )
    _validate_truck_tenant(truck, company)

    if odometer_km < truck.current_odometer:
        raise ValidationError(
            f"قراءة العداد ({odometer_km}) أقل من آخر قراءة معتمدة ({truck.current_odometer})."
        )
    if liters <= 0 or liters > truck.tank_capacity_liters:
        raise ValidationError(f"كمية الوقود يجب أن تكون بين 1 و {truck.tank_capacity_liters} لتر.")
    if amount <= 0:
        raise ValidationError("قيمة التفويلة يجب أن تكون أكبر من صفر.")

    payload = {
        "truck_id": truck.pk,
        "fill_date": str(fill_date),
        "odometer_km": odometer_km,
        "liters": str(liters),
        "amount": str(amount),
        "fill_type": fill_type,
        "note": note,
    }
    record = FuelRecord.unscoped_objects.create(
        company=company,
        truck=truck,
        fill_date=fill_date,
        odometer_km=odometer_km,
        liters=liters,
        amount=amount,
        fill_type=fill_type,
        note=note.strip(),
        attachment=attachment,
        status=AppendOnlyEventModel.Status.DRAFT,
        source=AppendOnlyEventModel.Source.MANUAL,
        original_payload=payload,
        created_by=actor,
    )
    log_action(
        company=company,
        actor=actor,
        action="fuel_record.created",
        entity_type="FuelRecord",
        entity_id=str(record.pk),
        new_values=payload,
        reason="تسجيل تفويلة وقود (مسودة)",
    )
    return record


@transaction.atomic
def create_odometer_reading(
    *,
    company: Company,
    actor: User,
    truck: Truck,
    reading_date: date,
    odometer_km: int,
    note: str = "",
    attachment: Any = None,
) -> OdometerReading:
    """Create a draft OdometerReading with non-rollback validation."""
    assert_user_role(
        actor,
        [UserRole.DATA_ENTRY, UserRole.REVIEWER, UserRole.OWNER],
        company=company,
    )
    _validate_truck_tenant(truck, company)

    if odometer_km < truck.current_odometer:
        raise ValidationError(
            f"قراءة العداد ({odometer_km}) أقل من آخر قراءة معتمدة ({truck.current_odometer})."
        )

    payload = {
        "truck_id": truck.pk,
        "reading_date": str(reading_date),
        "odometer_km": odometer_km,
        "note": note,
    }
    reading = OdometerReading.unscoped_objects.create(
        company=company,
        truck=truck,
        reading_date=reading_date,
        odometer_km=odometer_km,
        note=note.strip(),
        attachment=attachment,
        status=AppendOnlyEventModel.Status.DRAFT,
        source=AppendOnlyEventModel.Source.MANUAL,
        original_payload=payload,
        created_by=actor,
    )
    log_action(
        company=company,
        actor=actor,
        action="odometer_reading.created",
        entity_type="OdometerReading",
        entity_id=str(reading.pk),
        new_values=payload,
        reason="تسجيل قراءة عداد (مسودة)",
    )
    return reading


@transaction.atomic
def create_expense(
    *,
    company: Company,
    actor: User,
    truck: Truck,
    expense_date: date,
    category: str,
    amount: Decimal,
    odometer_km: int | None = None,
    note: str = "",
    attachment: Any = None,
) -> Expense:
    """Create a draft Expense record."""
    assert_user_role(
        actor,
        [UserRole.DATA_ENTRY, UserRole.REVIEWER, UserRole.OWNER],
        company=company,
    )
    _validate_truck_tenant(truck, company)

    if amount <= 0:
        raise ValidationError("قيمة المصروف يجب أن تكون أكبر من صفر.")

    payload = {
        "truck_id": truck.pk,
        "expense_date": str(expense_date),
        "category": category,
        "amount": str(amount),
        "odometer_km": odometer_km,
        "note": note,
    }
    expense = Expense.unscoped_objects.create(
        company=company,
        truck=truck,
        expense_date=expense_date,
        category=category,
        amount=amount,
        odometer_km=odometer_km,
        note=note.strip(),
        attachment=attachment,
        status=AppendOnlyEventModel.Status.DRAFT,
        source=AppendOnlyEventModel.Source.MANUAL,
        original_payload=payload,
        created_by=actor,
    )
    log_action(
        company=company,
        actor=actor,
        action="expense.created",
        entity_type="Expense",
        entity_id=str(expense.pk),
        new_values=payload,
        reason="تسجيل مصروف (مسودة)",
    )
    return expense


@transaction.atomic
def approve_entry(
    *,
    company: Company,
    actor: User,
    entry_type: str,
    entry_id: int,
) -> AppendOnlyEventModel:
    """Approve a draft operational entry (reviewer or owner only)."""
    assert_user_role(actor, [UserRole.REVIEWER, UserRole.OWNER], company=company)
    model_cls = ENTRY_MODEL_MAP.get(entry_type)
    if model_cls is None:
        raise ValidationError("نوع الحركة غير معروف.")

    entry = model_cls.objects.for_tenant(company).select_related("truck").get(pk=entry_id)
    if entry.status != AppendOnlyEventModel.Status.DRAFT:
        raise ValidationError("يمكن اعتماد المسودات فقط.")

    entry.status = AppendOnlyEventModel.Status.APPROVED
    entry.reviewed_by = actor
    entry.reviewed_at = timezone.now()
    entry.save(update_fields=["status", "reviewed_by", "reviewed_at", "updated_at"])

    entry_odo = getattr(entry, "odometer_km", None)
    if entry_odo and entry_odo > entry.truck.current_odometer:
        entry.truck.current_odometer = entry_odo
        entry.truck.save(update_fields=["current_odometer", "updated_at"])

    log_action(
        company=company,
        actor=actor,
        action=f"{entry_type}.approved",
        entity_type=model_cls.__name__,
        entity_id=str(entry.pk),
        old_values={"status": "draft"},
        new_values={"status": "approved"},
        reason="اعتماد الحركة بعد المراجعة",
    )
    return entry


@transaction.atomic
def reverse_entry(
    *,
    company: Company,
    actor: User,
    entry_type: str,
    entry_id: int,
    reason: str,
) -> AppendOnlyEventModel:
    """Reverse/reject an operational entry with a mandatory reason (reviewer or owner only)."""
    assert_user_role(actor, [UserRole.REVIEWER, UserRole.OWNER], company=company)
    if not reason or not reason.strip():
        raise ValidationError("يجب إدخال سبب واضح للعكس أو الرفض.")

    model_cls = ENTRY_MODEL_MAP.get(entry_type)
    if model_cls is None:
        raise ValidationError("نوع الحركة غير معروف.")

    entry = model_cls.objects.for_tenant(company).get(pk=entry_id)
    if entry.status == AppendOnlyEventModel.Status.REVERSED:
        raise ValidationError("هذه الحركة معكوسة بالفعل.")

    old_status = entry.status
    entry.status = AppendOnlyEventModel.Status.REVERSED
    entry.reviewed_by = actor
    entry.reviewed_at = timezone.now()
    entry.reversal_reason = reason.strip()
    entry.save(
        update_fields=["status", "reviewed_by", "reviewed_at", "reversal_reason", "updated_at"]
    )

    log_action(
        company=company,
        actor=actor,
        action=f"{entry_type}.reversed",
        entity_type=model_cls.__name__,
        entity_id=str(entry.pk),
        old_values={"status": old_status},
        new_values={"status": "reversed"},
        reason=reason.strip(),
    )
    return entry
```

---
## `apps/operations/forms.py`

**الشرح:** نماذج `FuelRecordForm` و`OdometerReadingForm` و`ExpenseForm` مع عزل الشاحنات حسب الشركة.

```python
"""Arabic-localized forms for Fuel, Odometer, and Expense entries."""

from django import forms
from django.utils import timezone

from apps.fleet.models import Truck
from apps.operations.models import Expense, FuelRecord, OdometerReading


class _TenantTruckFormMixin:
    def _scope_trucks(self, company: object) -> None:
        if company is not None and "truck" in self.fields:
            self.fields["truck"].queryset = Truck.objects.for_tenant(company)
            self.fields["truck"].empty_label = "اختر الشاحنة"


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
            "note",
            "attachment",
        ]
        widgets = {
            "fill_date": forms.DateInput(attrs={"type": "date"}),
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
            "category",
            "amount",
            "odometer_km",
            "note",
            "attachment",
        ]
        widgets = {
            "expense_date": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args: object, company: object = None, **kwargs: object) -> None:
        super().__init__(*args, **kwargs)
        self._scope_trucks(company)
        self.fields["expense_date"].initial = timezone.localdate()
```

---
## `apps/operations/views.py`

**الشرح:** عروض `operations_entry` (إدخال الحركات)، `review_list` (المراجعة والاعتماد للمراجع/المالك)، و`review_export`.

```python
"""Operations views: data entry (Fuel/Odometer/Expense) and review/approval."""

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render

from apps.accounts.models import UserRole
from apps.core.context_processors import get_ui_lang
from apps.core.exports import build_xlsx_response
from apps.core.models import AppendOnlyEventModel
from apps.core.permissions import require_roles
from apps.operations.forms import ExpenseForm, FuelRecordForm, OdometerReadingForm
from apps.operations.models import Expense, FuelRecord, OdometerReading
from apps.operations.services import (
    approve_entry,
    create_expense,
    create_fuel_record,
    create_odometer_reading,
    reverse_entry,
)


@require_roles(UserRole.DATA_ENTRY, UserRole.REVIEWER, UserRole.OWNER)
def operations_entry(request: HttpRequest) -> HttpResponse:
    """Operations View for logging Fuel, Odometer, and Expense drafts."""
    entry_type = request.POST.get("entry_type") or request.GET.get("type") or "fuel"
    if entry_type not in ("fuel", "odo", "exp"):
        entry_type = "fuel"

    fuel_form = FuelRecordForm(company=request.tenant)
    odo_form = OdometerReadingForm(company=request.tenant)
    exp_form = ExpenseForm(company=request.tenant)

    if request.method == "POST":
        try:
            if entry_type == "fuel":
                fuel_form = FuelRecordForm(request.POST, request.FILES, company=request.tenant)
                if fuel_form.is_valid():
                    rec = create_fuel_record(
                        company=request.tenant,
                        actor=request.user,
                        **fuel_form.cleaned_data,
                    )
                    messages.success(request, f"تم حفظ تفويلة الوقود كمسودة (#{rec.pk}).")
                    return redirect(f"{request.path}?type=fuel")
            elif entry_type == "odo":
                odo_form = OdometerReadingForm(request.POST, request.FILES, company=request.tenant)
                if odo_form.is_valid():
                    rec = create_odometer_reading(
                        company=request.tenant,
                        actor=request.user,
                        **odo_form.cleaned_data,
                    )
                    messages.success(request, f"تم حفظ قراءة العداد كمسودة (#{rec.pk}).")
                    return redirect(f"{request.path}?type=odo")
            else:
                exp_form = ExpenseForm(request.POST, request.FILES, company=request.tenant)
                if exp_form.is_valid():
                    rec = create_expense(
                        company=request.tenant,
                        actor=request.user,
                        **exp_form.cleaned_data,
                    )
                    messages.success(request, f"تم حفظ المصروف كمسودة (#{rec.pk}).")
                    return redirect(f"{request.path}?type=exp")
        except ValidationError as exc:
            messages.error(request, "; ".join(exc.messages))

    active_form = {"fuel": fuel_form, "odo": odo_form, "exp": exp_form}[entry_type]

    return render(
        request,
        "core/operations_home.html",
        {
            "active_nav": "operations",
            "entry_type": entry_type,
            "form": active_form,
        },
    )


@require_roles(UserRole.REVIEWER, UserRole.OWNER)
def review_list(request: HttpRequest) -> HttpResponse:
    """Reviewer & Owner view for approving or reversing operational entries."""
    if request.method == "POST":
        action = request.POST.get("action")
        entry_type = request.POST.get("entry_type", "")
        entry_id = request.POST.get("entry_id", "")
        reason = request.POST.get("reason", "")
        try:
            if action == "approve":
                approve_entry(
                    company=request.tenant,
                    actor=request.user,
                    entry_type=entry_type,
                    entry_id=int(entry_id),
                )
                messages.success(request, f"تم اعتماد الحركة #{entry_id} بنجاح.")
            elif action == "reverse":
                reverse_entry(
                    company=request.tenant,
                    actor=request.user,
                    entry_type=entry_type,
                    entry_id=int(entry_id),
                    reason=reason or "رفض بعد المراجعة",
                )
                messages.success(request, f"تم عكس/رفض الحركة #{entry_id}.")
        except (ValidationError, ValueError) as exc:
            msg = "; ".join(exc.messages) if hasattr(exc, "messages") else str(exc)
            messages.error(request, msg)
        return redirect("operations:review")

    status_filter = request.GET.get("status", "all")
    entries: list[dict[str, object]] = []

    for r in FuelRecord.objects.for_tenant(request.tenant).select_related("truck", "created_by"):
        entries.append(
            {
                "id": r.pk,
                "type_key": "fuel",
                "type_label": "تفويلة وقود",
                "truck": r.truck,
                "date": r.fill_date,
                "value_label": f"{r.amount} ج.م · {r.liters} لتر",
                "has_doc": bool(r.attachment),
                "status": r.status,
                "status_label": r.get_status_display(),
                "created_at": r.created_at,
            }
        )
    for r in OdometerReading.objects.for_tenant(request.tenant).select_related(
        "truck", "created_by"
    ):
        entries.append(
            {
                "id": r.pk,
                "type_key": "odo",
                "type_label": "قراءة عداد",
                "truck": r.truck,
                "date": r.reading_date,
                "value_label": f"{r.odometer_km:,} كم",
                "has_doc": bool(r.attachment),
                "status": r.status,
                "status_label": r.get_status_display(),
                "created_at": r.created_at,
            }
        )
    for r in Expense.objects.for_tenant(request.tenant).select_related("truck", "created_by"):
        entries.append(
            {
                "id": r.pk,
                "type_key": "exp",
                "type_label": f"مصروف ({r.get_category_display()})",
                "truck": r.truck,
                "date": r.expense_date,
                "value_label": f"{r.amount} ج.م",
                "has_doc": bool(r.attachment),
                "status": r.status,
                "status_label": r.get_status_display(),
                "created_at": r.created_at,
            }
        )

    if status_filter == "draft":
        entries = [e for e in entries if e["status"] == AppendOnlyEventModel.Status.DRAFT]
    elif status_filter == "done":
        entries = [e for e in entries if e["status"] != AppendOnlyEventModel.Status.DRAFT]

    entries.sort(key=lambda e: str(e["created_at"]), reverse=True)

    return render(
        request,
        "operations/review_list.html",
        {
            "active_nav": "review",
            "entries": entries,
            "status_filter": status_filter,
        },
    )


@require_roles(UserRole.REVIEWER, UserRole.OWNER)
def review_export(request: HttpRequest) -> HttpResponse:
    """Export tenant operational entries to Excel (.xlsx) — reviewer or owner only."""
    is_en = get_ui_lang(request) == "en"
    rows: list[list[object]] = []

    for r in FuelRecord.objects.for_tenant(request.tenant).select_related("truck"):
        rows.append(
            [
                r.pk,
                r.truck.code,
                "Fuel" if is_en else "تفويلة وقود",
                str(r.fill_date),
                r.odometer_km,
                float(r.liters),
                float(r.amount),
                r.get_status_display(),
            ]
        )
    for r in OdometerReading.objects.for_tenant(request.tenant).select_related("truck"):
        rows.append(
            [
                r.pk,
                r.truck.code,
                "Odometer" if is_en else "قراءة عداد",
                str(r.reading_date),
                r.odometer_km,
                "",
                "",
                r.get_status_display(),
            ]
        )
    for r in Expense.objects.for_tenant(request.tenant).select_related("truck"):
        rows.append(
            [
                r.pk,
                r.truck.code,
                f"Expense ({r.get_category_display()})"
                if is_en
                else f"مصروف ({r.get_category_display()})",
                str(r.expense_date),
                r.odometer_km or "",
                "",
                float(r.amount),
                r.get_status_display(),
            ]
        )

    headers = (
        ["ID", "Truck", "Type", "Date", "Odometer (km)", "Liters", "Amount", "Status"]
        if is_en
        else ["الرقم", "الشاحنة", "النوع", "التاريخ", "العداد (كم)", "اللترات", "القيمة", "الحالة"]
    )
    return build_xlsx_response(
        filename=f"entries-{request.tenant.slug}.xlsx",
        sheets=[("Entries" if is_en else "الحركات", headers, rows)],
        rtl=not is_en,
    )
```

---
## `apps/operations/urls.py`

**الشرح:** مسارات `/ops/entry/` و`/ops/review/` و`/ops/review/export/`.

```python
"""Operations URL routing."""

from django.urls import path

from apps.operations.views import operations_entry, review_export, review_list

app_name = "operations"

urlpatterns = [
    path("review/", review_list, name="review"),
    path("review/export/", review_export, name="review_export"),
    path("entry/", operations_entry, name="entry"),
]
```

---
## `apps/operations/admin.py`

**الشرح:** تسجيل نماذج الحركات في Django Admin.

```python
from django.contrib import admin

from apps.operations.models import Expense, FuelRecord, OdometerReading

admin.site.register(OdometerReading)
admin.site.register(FuelRecord)
admin.site.register(Expense)
```

---
## `apps/maintenance/__init__.py`

**الشرح:** تطبيق الصيانة الدورية (`apps.maintenance`).

```python
"""Maintenance domain app."""
```

---
## `apps/maintenance/apps.py`

**الشرح:** إعدادات تطبيق `MaintenanceConfig`.

```python
from django.apps import AppConfig


class MaintenanceConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.maintenance"
    verbose_name = "الصيانة الدورية"
```

---
## `apps/maintenance/models.py`

**الشرح:** نموذج `MaintenanceRecord` (يرث `AppendOnlyEventModel`) لتسجيل الصيانات المنفذة وتكاليفها والموعد القادم.

```python
"""Preventive maintenance record model (append-only, tenant-scoped)."""

from django.db import models

from apps.core.models import AppendOnlyEventModel
from apps.fleet.models import Truck


class MaintenanceRecord(AppendOnlyEventModel):
    """Completed preventive maintenance service event for a truck."""

    truck = models.ForeignKey(
        Truck,
        verbose_name="الشاحنة",
        on_delete=models.PROTECT,
        related_name="maintenance_records",
    )
    service_date = models.DateField("تاريخ الصيانة", db_index=True)
    odometer_km = models.PositiveIntegerField("قراءة العداد عند الصيانة (كم)")
    service_type = models.CharField("نوع الصيانة", max_length=120, default="صيانة دورية")
    cost_amount = models.DecimalField("التكلفة (ج.م)", max_digits=10, decimal_places=2, default=0)
    next_due_odometer = models.PositiveIntegerField("الموعد القادم (كم)")
    note = models.CharField("ملاحظات", max_length=255, blank=True)

    class Meta:
        verbose_name = "سجل صيانة"
        verbose_name_plural = "سجلات الصيانة"
        ordering = ["-service_date", "-id"]

    def __str__(self) -> str:
        return f"{self.truck.code} — {self.service_type} ({self.service_date})"
```

---
## `apps/maintenance/services.py`

**الشرح:** خدمة `log_maintenance_service()`: تتحقق من العداد، تحفظ سجل الصيانة، وتحدّث `next_service_odometer` للشاحنة وتسجل في `AuditLog`.

```python
"""Service layer for logging preventive maintenance."""

from datetime import date
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction

from apps.accounts.models import User, UserRole
from apps.audit.services import log_action
from apps.core.models import AppendOnlyEventModel
from apps.core.permissions import assert_user_role
from apps.fleet.models import Truck
from apps.maintenance.models import MaintenanceRecord
from apps.tenants.models import Company


@transaction.atomic
def log_maintenance_service(
    *,
    company: Company,
    actor: User,
    truck: Truck,
    service_date: date,
    odometer_km: int,
    service_type: str = "صيانة دورية",
    cost_amount: Decimal = Decimal("0"),
    next_due_odometer: int | None = None,
    note: str = "",
) -> MaintenanceRecord:
    """Log a preventive maintenance service and update the truck's next service odometer."""
    assert_user_role(
        actor,
        [UserRole.DATA_ENTRY, UserRole.REVIEWER, UserRole.OWNER],
        company=company,
    )
    if truck.company_id != company.pk:
        raise ValueError("الشاحنة المحددة لا تنتمي لنفس الشركة.")

    if odometer_km < truck.current_odometer:
        raise ValidationError(
            f"قراءة العداد ({odometer_km}) أقل من العداد الحالي للشاحنة ({truck.current_odometer})."
        )

    computed_next = next_due_odometer or (odometer_km + 10000)
    if computed_next <= odometer_km:
        raise ValidationError("الموعد القادم للصيانة يجب أن يكون أكبر من قراءة العداد الحالية.")

    payload = {
        "truck_id": truck.pk,
        "service_date": str(service_date),
        "odometer_km": odometer_km,
        "service_type": service_type,
        "cost_amount": str(cost_amount),
        "next_due_odometer": computed_next,
    }
    record = MaintenanceRecord.unscoped_objects.create(
        company=company,
        truck=truck,
        service_date=service_date,
        odometer_km=odometer_km,
        service_type=service_type.strip(),
        cost_amount=cost_amount,
        next_due_odometer=computed_next,
        note=note.strip(),
        status=AppendOnlyEventModel.Status.APPROVED,
        source=AppendOnlyEventModel.Source.MANUAL,
        original_payload=payload,
        created_by=actor,
        reviewed_by=actor,
    )

    truck.current_odometer = max(truck.current_odometer, odometer_km)
    truck.next_service_odometer = computed_next
    truck.save(update_fields=["current_odometer", "next_service_odometer", "updated_at"])

    log_action(
        company=company,
        actor=actor,
        action="maintenance.logged",
        entity_type="MaintenanceRecord",
        entity_id=str(record.pk),
        new_values=payload,
        reason=f"تسجيل صيانة للشاحنة {truck.code}",
    )
    return record
```

---
## `apps/maintenance/forms.py`

**الشرح:** نموذج `MaintenanceForm` مع عزل الشاحنات حسب الشركة.

```python
"""Arabic-localized Maintenance form."""

from django import forms
from django.utils import timezone

from apps.fleet.models import Truck
from apps.maintenance.models import MaintenanceRecord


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
```

---
## `apps/maintenance/views.py`

**الشرح:** عروض `maintenance_list` (مؤشرات الصيانة، جدول الشاحنات، ونموذج التسجيل) و`maintenance_export`.

```python
"""Maintenance views: schedule overview and service logging form."""

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render

from apps.accounts.models import UserRole
from apps.core.context_processors import get_ui_lang
from apps.core.exports import build_xlsx_response
from apps.core.permissions import require_roles
from apps.fleet.models import Truck
from apps.maintenance.forms import MaintenanceForm
from apps.maintenance.models import MaintenanceRecord
from apps.maintenance.services import log_maintenance_service


@require_roles(UserRole.DATA_ENTRY, UserRole.REVIEWER, UserRole.OWNER)
def maintenance_list(request: HttpRequest) -> HttpResponse:
    """Display truck maintenance schedule and handle new maintenance logging."""
    form = MaintenanceForm(company=request.tenant)

    if request.method == "POST":
        form = MaintenanceForm(request.POST, company=request.tenant)
        if form.is_valid():
            try:
                rec = log_maintenance_service(
                    company=request.tenant,
                    actor=request.user,
                    **form.cleaned_data,
                )
                messages.success(
                    request,
                    (
                        f"تم تسجيل صيانة الشاحنة {rec.truck.code}. "
                        f"الموعد القادم: {rec.next_due_odometer:,} كم."
                    ),
                )
                return redirect("maintenance:list")
            except ValidationError as exc:
                messages.error(request, "; ".join(exc.messages))

    trucks = sorted(
        Truck.objects.for_tenant(request.tenant).select_related("driver"),
        key=lambda t: t.remaining_service_km,
    )
    overdue_count = sum(1 for t in trucks if t.remaining_service_km < 0)
    near_count = sum(1 for t in trucks if 0 <= t.remaining_service_km < 1500)
    ok_count = sum(1 for t in trucks if t.remaining_service_km >= 1500)
    recent_records = MaintenanceRecord.objects.for_tenant(request.tenant).select_related("truck")[
        :10
    ]

    return render(
        request,
        "maintenance/maintenance_list.html",
        {
            "active_nav": "maintenance",
            "trucks": trucks,
            "overdue_count": overdue_count,
            "near_count": near_count,
            "ok_count": ok_count,
            "recent_records": recent_records,
            "form": form,
        },
    )


@require_roles(UserRole.DATA_ENTRY, UserRole.REVIEWER, UserRole.OWNER)
def maintenance_export(request: HttpRequest) -> HttpResponse:
    """Export truck maintenance schedule to Excel (.xlsx)."""
    is_en = get_ui_lang(request) == "en"
    trucks = sorted(
        Truck.objects.for_tenant(request.tenant).select_related("driver"),
        key=lambda t: t.remaining_service_km,
    )
    headers = (
        ["Truck", "Driver", "Current Odometer", "Next Service", "Remaining (km)"]
        if is_en
        else ["الشاحنة", "السائق", "العداد الحالي", "موعد الصيانة", "المتبقي (كم)"]
    )
    rows = [
        [
            t.code,
            t.driver.name if t.driver else "",
            t.current_odometer,
            t.next_service_odometer,
            t.remaining_service_km,
        ]
        for t in trucks
    ]
    return build_xlsx_response(
        filename=f"maintenance-{request.tenant.slug}.xlsx",
        sheets=[("Maintenance" if is_en else "الصيانة", headers, rows)],
        rtl=not is_en,
    )
```

---
## `apps/maintenance/urls.py`

**الشرح:** مسارات `/maintenance/` و`/maintenance/export/`.

```python
"""Maintenance URL routing."""

from django.urls import path

from apps.maintenance.views import maintenance_export, maintenance_list

app_name = "maintenance"

urlpatterns = [
    path("", maintenance_list, name="list"),
    path("export/", maintenance_export, name="export"),
]
```

---
## `apps/maintenance/admin.py`

**الشرح:** تسجيل `MaintenanceRecord` في Django Admin.

```python
from django.contrib import admin

from apps.maintenance.models import MaintenanceRecord

admin.site.register(MaintenanceRecord)
```

---
