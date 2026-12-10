# 03 — تطبيقات النواة والأمان (`core`, `tenants`, `accounts`, `audit`)

يحتوي على الكود الكامل وشرح كل ملف في تطبيقات البنية الأساسية والعزل الأمني والصلاحيات وسجل التدقيق.

---
## `apps/core/__init__.py`

**الشرح:** تطبيق النواة المشتركة (`apps.core`).

```python
"""Core shared models, permissions, and navigation views."""
```

---
## `apps/core/apps.py`

**الشرح:** إعدادات تطبيق النواة `CoreConfig`.

```python
from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.core"
    verbose_name = "النواة"
```

---
## `apps/core/models.py`

**الشرح:** النماذج المجردة الأساسية: `TimeStampedModel` (طوابع الوقت)، `TenantScopedModel` (يربط كل سجل بـ `Company` ويفعّل `TenantScopedManager`)، و`AppendOnlyEventModel` (دورة حياة `draft -> approved -> reversed` ومنع الحذف النهائي `delete()`).

```python
"""Shared abstract base models enforcing multi-tenancy and append-only invariants."""

from typing import Any

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.tenants.managers import TenantScopedManager, TenantUnscopedManager


class TimeStampedModel(models.Model):
    """Abstract base model with creation and modification timestamps."""

    created_at = models.DateTimeField("تاريخ الإنشاء", auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField("تاريخ التحديث", auto_now=True)

    class Meta:
        abstract = True


class TenantScopedModel(TimeStampedModel):
    """Abstract base model for all tenant-owned business entities."""

    company = models.ForeignKey(
        "tenants.Company",
        verbose_name="الشركة",
        on_delete=models.PROTECT,
        db_index=True,
        related_name="%(app_label)s_%(class)s_set",
    )

    objects = TenantScopedManager()
    unscoped_objects = TenantUnscopedManager()

    class Meta:
        abstract = True


class AppendOnlyEventModel(TenantScopedModel):
    """
    Abstract base model for financial/operational events.

    Enforces:
    - Status lifecycle: draft -> approved -> reversed
    - Provenance fields: source, original_payload, created_by, reviewed_by, reviewed_at
    - No hard deletes at the model level
    """

    class Status(models.TextChoices):
        DRAFT = "draft", "مسودة"
        APPROVED = "approved", "معتمد"
        REVERSED = "reversed", "معكوس"

    class Source(models.TextChoices):
        MANUAL = "manual", "إدخال يدوي"
        WHATSAPP = "whatsapp", "واتساب"
        EXCEL_IMPORT = "excel_import", "استيراد إكسل"

    status = models.CharField(
        "الحالة",
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        db_index=True,
    )
    source = models.CharField(
        "المصدر",
        max_length=20,
        choices=Source.choices,
        default=Source.MANUAL,
    )
    original_payload = models.JSONField("البيانات الأصلية", default=dict, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="أنشئ بواسطة",
        on_delete=models.PROTECT,
        related_name="%(app_label)s_%(class)s_created",
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="روجع بواسطة",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="%(app_label)s_%(class)s_reviewed",
    )
    reviewed_at = models.DateTimeField("تاريخ المراجعة", null=True, blank=True)
    reversal_reason = models.TextField("سبب العكس/التعديل", blank=True)

    class Meta:
        abstract = True

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        raise ValidationError("لا يمكن حذف السجلات المالية والتشغيلية؛ يجب إنشاء قيد عكسي.")
```

---
## `apps/core/permissions.py`

**الشرح:** حراس الصلاحيات (RBAC): `assert_user_role()` لطبقة الخدمات، ومزخرف `@require_roles(...)` لحماية الـ Views ومنع الوصول العابر للشركات.

```python
"""RBAC and tenant permission helpers for views and services."""

from collections.abc import Callable
from functools import wraps
from typing import TYPE_CHECKING, Any

from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.http import HttpRequest, HttpResponse

if TYPE_CHECKING:
    from apps.accounts.models import User
    from apps.tenants.models import Company


def assert_user_role(
    user: "User",
    allowed_roles: tuple[str, ...] | list[str],
    company: "Company | None" = None,
) -> None:
    """Service-layer guard verifying user authentication, tenant membership, and RBAC role."""
    if not user or not user.is_authenticated:
        raise PermissionDenied("يجب تسجيل الدخول أولاً.")
    if user.company_id is None:
        raise PermissionDenied("المستخدم غير مرتبط بأي شركة.")
    if company is not None and user.company_id != company.pk:
        raise PermissionDenied("غير مسموح بالوصول إلى بيانات شركة أخرى.")
    if user.role not in allowed_roles:
        raise PermissionDenied("ليست لديك الصلاحية اللازمة لتنفيذ هذا الإجراء.")


def require_roles(
    *allowed_roles: str,
) -> Callable[[Callable[..., Any]], Callable[..., HttpResponse]]:
    """View decorator enforcing authentication, active tenant, and RBAC role."""

    def decorator(view_func: Callable[..., Any]) -> Callable[..., HttpResponse]:
        @wraps(view_func)
        def _wrapped(request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            if getattr(request, "tenant", None) is None or request.user.company_id is None:
                raise PermissionDenied("الحساب غير مرتبط بشركة نشطة.")
            if request.user.role not in allowed_roles:
                raise PermissionDenied("ليست لديك الصلاحية اللازمة لعرض هذه الصفحة.")
            return view_func(request, *args, **kwargs)

        return _wrapped

    return decorator
```

---
## `apps/core/context_processors.py`

**الشرح:** دالة `get_ui_lang()` ومعالج السياق `ui_language()` لتمرير `ui_lang` (`ar`/`en`) و`ui_dir` (`rtl`/`ltr`) إلى كل القوالب.

```python
"""Template context processors for UI language (ar/en)."""

from django.http import HttpRequest


def get_ui_lang(request: HttpRequest) -> str:
    """Resolve active UI language ('ar' or 'en') from session or cookie."""
    lang = None
    if hasattr(request, "session"):
        lang = request.session.get("ui_lang")
    if lang not in ("ar", "en"):
        lang = request.COOKIES.get("fl_lang")
    return "en" if lang == "en" else "ar"


def ui_language(request: HttpRequest) -> dict[str, str]:
    """Expose `ui_lang` and `ui_dir` to all templates."""
    lang = get_ui_lang(request)
    return {
        "ui_lang": lang,
        "ui_dir": "ltr" if lang == "en" else "rtl",
    }
```

---
## `apps/core/templatetags/__init__.py`

**الشرح:** حزمة وسوم القوالب المخصصة.

```python
"""Core template tags package."""
```

---
## `apps/core/templatetags/ui_i18n.py`

**الشرح:** وسم القالب `{% bi 'عربي' 'English' %}` لعرض النصوص باللغة النشطة دون الحاجة لأدوات `gettext`.

```python
"""Bilingual Arabic/English template tag without requiring gettext binaries."""

from django import template

register = template.Library()


@register.simple_tag(takes_context=True)
def bi(context: dict[str, object], ar_text: str, en_text: str) -> str:
    """Return English text when `ui_lang == 'en'`, otherwise Arabic text."""
    return en_text if context.get("ui_lang") == "en" else ar_text
```

---
## `apps/core/exports.py`

**الشرح:** محرك تصدير Excel (`build_xlsx_response`) عبر `openpyxl`: يضبط اتجاه الورقة RTL/LTR، وينسق العناوين وعرض الأعمدة، ويحمي الخلايا من حقن الصيغ (`_sanitize_cell`).

```python
"""Tenant-safe Excel (.xlsx) export builder with formula-injection protection."""

from io import BytesIO
from typing import Any

from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.styles import Font

_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def _sanitize_cell(value: Any) -> Any:
    """Prevent spreadsheet formula injection while preserving numbers and dates."""
    if isinstance(value, str) and value.startswith(_FORMULA_PREFIXES):
        return "'" + value
    return value


def build_xlsx_response(
    *,
    filename: str,
    sheets: list[tuple[str, list[str], list[list[Any]]]],
    rtl: bool = True,
) -> HttpResponse:
    """
    Build an HttpResponse containing an .xlsx workbook.

    `sheets` is a list of `(sheet_title, headers, rows)` tuples.
    """
    wb = Workbook()
    # Remove default sheet once we populate our named sheets
    default_ws = wb.active

    for idx, (title, headers, rows) in enumerate(sheets):
        ws = default_ws if idx == 0 else wb.create_sheet()
        ws.title = title[:31]
        if rtl:
            ws.views.sheetView[0].rightToLeft = True

        ws.append([_sanitize_cell(h) for h in headers])
        for cell in ws[1]:
            cell.font = Font(bold=True)

        for row in rows:
            ws.append([_sanitize_cell(v) for v in row])

        for col_idx, col_cells in enumerate(ws.columns, start=1):
            max_len = max((len(str(c.value or "")) for c in col_cells), default=10)
            col_letter = ws.cell(row=1, column=col_idx).column_letter
            ws.column_dimensions[col_letter].width = min(max(max_len + 4, 12), 45)

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)

    response = HttpResponse(
        buffer.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response
```

---
## `apps/core/views.py`

**الشرح:** عروض النواة: `health_check`، `toggle_language`، `dashboard_redirect` (توجيه حسب الدور)، `operations_home`، `management_home` (لوحة الإدارة الحية)، و`management_export`.

```python
"""Core views: health check and role-aware Operations/Management shells."""

from django.contrib.auth.decorators import login_required
from django.db import connection
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from apps.accounts.models import UserRole
from apps.core.context_processors import get_ui_lang
from apps.core.exports import build_xlsx_response
from apps.core.models import AppendOnlyEventModel
from apps.core.permissions import require_roles
from apps.fleet.models import Truck
from apps.operations.models import Expense, FuelRecord, OdometerReading
from apps.operations.views import operations_entry


def toggle_language(request: HttpRequest) -> HttpResponse:
    """Toggle UI language between Arabic ('ar') and English ('en')."""
    current = get_ui_lang(request)
    new_lang = "en" if current == "ar" else "ar"
    request.session["ui_lang"] = new_lang
    next_url = request.POST.get("next") or request.META.get("HTTP_REFERER") or "/"
    if not url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        next_url = "/"
    response = redirect(next_url)
    response.set_cookie("fl_lang", new_lang, max_age=365 * 24 * 60 * 60, samesite="Lax")
    return response


def health_check(request: HttpRequest) -> JsonResponse:
    """Liveness/readiness endpoint verifying database connectivity."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
    return JsonResponse({"status": "ok"})


@login_required
def dashboard_redirect(request: HttpRequest) -> HttpResponse:
    """Route authenticated users to Management View (owner) or Operations View."""
    if request.user.role == UserRole.OWNER:
        return redirect("core:management_home")
    return redirect("core:operations_home")


@require_roles(UserRole.DATA_ENTRY, UserRole.REVIEWER, UserRole.OWNER)
def operations_home(request: HttpRequest) -> HttpResponse:
    """Desktop-first Operations View for daily data entry (Fuel/Odometer/Expense)."""
    return operations_entry(request)


@require_roles(UserRole.OWNER)
def management_home(request: HttpRequest) -> HttpResponse:
    """Mobile-responsive Management View with live tenant KPIs (owner only)."""
    trucks = list(Truck.objects.for_tenant(request.tenant).select_related("driver"))
    pending_count = (
        FuelRecord.objects.for_tenant(request.tenant)
        .filter(status=AppendOnlyEventModel.Status.DRAFT)
        .count()
        + OdometerReading.objects.for_tenant(request.tenant)
        .filter(status=AppendOnlyEventModel.Status.DRAFT)
        .count()
        + Expense.objects.for_tenant(request.tenant)
        .filter(status=AppendOnlyEventModel.Status.DRAFT)
        .count()
    )
    overdue_maint = sum(1 for t in trucks if t.remaining_service_km < 0)
    near_maint = sum(1 for t in trucks if 0 <= t.remaining_service_km < 1500)
    sorted_trucks = sorted(trucks, key=lambda t: t.remaining_service_km)

    return render(
        request,
        "core/management_home.html",
        {
            "active_nav": "management",
            "company_settings": request.tenant.settings,
            "trucks": trucks,
            "sorted_trucks": sorted_trucks[:4],
            "pending_count": pending_count,
            "overdue_maint": overdue_maint,
            "near_maint": near_maint,
            "total_alerts": overdue_maint + pending_count,
        },
    )


@require_roles(UserRole.OWNER)
def management_export(request: HttpRequest) -> HttpResponse:
    """Export multi-sheet Overview workbook (Trucks + Maintenance) — owner only."""
    is_en = get_ui_lang(request) == "en"
    trucks = list(Truck.objects.for_tenant(request.tenant).select_related("driver"))

    truck_headers = (
        ["Code", "Plate", "Model", "Driver", "Odometer", "Next Service", "Remaining (km)"]
        if is_en
        else ["الكود", "اللوحة", "الموديل", "السائق", "العداد", "الصيانة القادمة", "المتبقي (كم)"]
    )
    truck_rows = [
        [
            t.code,
            t.plate_number,
            t.model_name,
            t.driver.name if t.driver else "",
            t.current_odometer,
            t.next_service_odometer,
            t.remaining_service_km,
        ]
        for t in trucks
    ]
    return build_xlsx_response(
        filename=f"fleet-overview-{request.tenant.slug}.xlsx",
        sheets=[("Fleet Overview" if is_en else "ملخص الأسطول", truck_headers, truck_rows)],
        rtl=not is_en,
    )
```

---
## `apps/core/urls.py`

**الشرح:** مسارات النواة: `/health/`، `/lang/toggle/`، `/`، `/operations/`، `/management/`، `/management/export/`.

```python
"""Core URL routing."""

from django.urls import path

from apps.core.views import (
    dashboard_redirect,
    health_check,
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
    path("management/export/", management_export, name="management_export"),
]
```

---
## `apps/tenants/__init__.py`

**الشرح:** تطبيق إدارة الشركات/المستأجرين (`apps.tenants`).

```python
"""Tenants domain app."""
```

---
## `apps/tenants/apps.py`

**الشرح:** إعدادات تطبيق `TenantsConfig`.

```python
from django.apps import AppConfig


class TenantsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.tenants"
    verbose_name = "الشركات (المستأجرون)"
```

---
## `apps/tenants/context.py`

**الشرح:** إدارة سياق المستأجر النشط باستخدام `contextvars.ContextVar` مع مدير السياق `tenant_context(company)`.

```python
"""Request/task-scoped tenant context using contextvars."""

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from apps.tenants.models import Company

_current_tenant: ContextVar["Company | None"] = ContextVar("current_tenant", default=None)


def get_current_tenant() -> "Company | None":
    """Return the active tenant Company for the current execution context, or None."""
    return _current_tenant.get()


def set_current_tenant(company: "Company | None") -> None:
    """Bind the active tenant Company to the current execution context."""
    _current_tenant.set(company)


def clear_current_tenant() -> None:
    """Clear the active tenant from the current execution context."""
    _current_tenant.set(None)


@contextmanager
def tenant_context(company: "Company | None") -> Iterator[None]:
    """Temporarily bind a tenant Company inside a with-block (useful for jobs/tests)."""
    token = _current_tenant.set(company)
    try:
        yield
    finally:
        _current_tenant.reset(token)
```

---
## `apps/tenants/models.py`

**الشرح:** نموذج `Company` وإعدادات العتبات الافتراضية `DEFAULT_COMPANY_SETTINGS` ودالة `get_setting()`.

```python
"""Company (Tenant) model and per-tenant configurable settings."""

from typing import Any

from django.db import models

DEFAULT_COMPANY_SETTINGS: dict[str, Any] = {
    "fuel_variance_pct": 15,
    "missing_data_days_threshold": 2,
    "large_expense_approval_limit": 5000,
    "maintenance_km_warning_buffer": 1000,
    "maintenance_days_warning_buffer": 14,
}


def default_company_settings() -> dict[str, Any]:
    """Return a fresh copy of default per-tenant operational settings."""
    return dict(DEFAULT_COMPANY_SETTINGS)


class Company(models.Model):
    """Represents a fleet-owning tenant company."""

    name = models.CharField("اسم الشركة", max_length=200)
    slug = models.SlugField("المعرّف المختصر", max_length=100, unique=True)
    is_active = models.BooleanField("نشطة", default=True, db_index=True)
    settings = models.JSONField("إعدادات الشركة", default=default_company_settings, blank=True)
    created_at = models.DateTimeField("تاريخ الإنشاء", auto_now_add=True)
    updated_at = models.DateTimeField("تاريخ التحديث", auto_now=True)

    class Meta:
        verbose_name = "شركة"
        verbose_name_plural = "الشركات"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name

    def get_setting(self, key: str, default: Any = None) -> Any:
        """Read a tenant setting with fallback to DEFAULT_COMPANY_SETTINGS."""
        if isinstance(self.settings, dict) and key in self.settings:
            return self.settings[key]
        if key in DEFAULT_COMPANY_SETTINGS:
            return DEFAULT_COMPANY_SETTINGS[key]
        return default
```

---
## `apps/tenants/managers.py`

**الشرح:** مدير الاستعلام المعزول `TenantScopedManager` (Fail-Closed: يرجع `.none()` بدون سياق مستأجر، ويمنع `.for_tenant()` العابر للشركات) و`TenantUnscopedManager` للاستخدامات النظامية.

```python
"""Centralized tenant-scoped QuerySet and Manager."""

from typing import TYPE_CHECKING, Any

from django.core.exceptions import PermissionDenied
from django.db import models

from apps.tenants.context import get_current_tenant

if TYPE_CHECKING:
    from apps.tenants.models import Company


class TenantQuerySet(models.QuerySet):
    """QuerySet providing explicit tenant filtering."""

    def for_tenant(self, company: "Company") -> "TenantQuerySet":
        if company is None:
            raise ValueError("يجب تحديد الشركة (المستأجر) للاستعلام.")
        active_tenant = get_current_tenant()
        if active_tenant is not None and active_tenant.pk != company.pk:
            raise PermissionDenied("غير مسموح بالوصول إلى بيانات شركة أخرى.")
        return self.filter(company_id=company.pk)


class TenantScopedManager(models.Manager):
    """
    Fail-closed manager that automatically scopes queries to the active tenant.

    - When an active tenant is bound in contextvars, all queries are filtered to it.
    - When no tenant is bound, `.all()` returns `.none()` to prevent accidental leaks.
    - Calling `.for_tenant(company)` explicitly scopes to `company` (and still
      rejects cross-tenant access if a different tenant is currently active).
    """

    queryset_class = TenantQuerySet

    def get_queryset(self) -> TenantQuerySet:
        qs = self.queryset_class(self.model, using=self._db)
        tenant = get_current_tenant()
        if tenant is None:
            return qs.none()
        return qs.filter(company_id=tenant.pk)

    def for_tenant(self, company: "Company") -> TenantQuerySet:
        if company is None:
            raise ValueError("يجب تحديد الشركة (المستأجر) للاستعلام.")
        active_tenant = get_current_tenant()
        if active_tenant is not None and active_tenant.pk != company.pk:
            raise PermissionDenied("غير مسموح بالوصول إلى بيانات شركة أخرى.")
        return self.queryset_class(self.model, using=self._db).filter(company_id=company.pk)


class TenantUnscopedManager(models.Manager):
    """Explicit unscoped manager reserved for migrations, admin, and test fixtures."""

    def get_queryset(self) -> TenantQuerySet:
        return TenantQuerySet(self.model, using=self._db)

    def create(self, **kwargs: Any) -> Any:
        return super().create(**kwargs)
```

---
## `apps/tenants/middleware.py`

**الشرح:** `TenantMiddleware`: يقرأ شركة المستخدم المصادق عليه، يتحقق من نشاطها، يربط `request.tenant` و`ContextVar` طوال الطلب، ويمسح السياق في `finally`.

```python
"""Middleware to bind the authenticated user's Company to the request & context."""

from collections.abc import Callable

from django.core.exceptions import PermissionDenied
from django.http import HttpRequest, HttpResponse

from apps.tenants.context import clear_current_tenant, set_current_tenant


class TenantMiddleware:
    """Resolve request.tenant from authenticated user and isolate contextvars per request."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        clear_current_tenant()
        request.tenant = None

        user = getattr(request, "user", None)
        if user is not None and user.is_authenticated:
            company = getattr(user, "company", None)
            if company is not None:
                if not company.is_active:
                    raise PermissionDenied("حساب الشركة غير نشط حالياً.")
                request.tenant = company
                set_current_tenant(company)

        try:
            return self.get_response(request)
        finally:
            clear_current_tenant()
```

---
## `apps/tenants/services.py`

**الشرح:** خدمات `create_company()` و`update_company_settings()` (للمالك فقط مع تسجيل فوري في `AuditLog`).

```python
"""Service layer for Company (tenant) creation and configuration."""

from typing import TYPE_CHECKING, Any

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction

from apps.tenants.models import DEFAULT_COMPANY_SETTINGS, Company, default_company_settings

if TYPE_CHECKING:
    from apps.accounts.models import User


def create_company(*, name: str, slug: str, settings: dict[str, Any] | None = None) -> Company:
    """Create a new tenant Company with validated default settings."""
    merged_settings = default_company_settings()
    if settings:
        merged_settings.update(settings)
    return Company.objects.create(name=name, slug=slug, settings=merged_settings)


@transaction.atomic
def update_company_settings(
    *,
    company: Company,
    actor: "User",
    settings_patch: dict[str, Any],
    reason: str = "",
) -> Company:
    """Update per-tenant operational thresholds (owner only) and record an AuditLog."""
    from apps.accounts.models import UserRole
    from apps.audit.services import log_action

    if actor.company_id != company.pk or actor.role != UserRole.OWNER:
        raise PermissionDenied("فقط مالك الشركة يمكنه تعديل إعدادات الشركة.")

    if not settings_patch:
        raise ValidationError("لا توجد إعدادات للتحديث.")

    unknown_keys = set(settings_patch.keys()) - set(DEFAULT_COMPANY_SETTINGS.keys())
    if unknown_keys:
        raise ValidationError(f"مفاتيح إعدادات غير معروفة: {', '.join(sorted(unknown_keys))}")

    old_settings = dict(company.settings or {})
    new_settings = {**default_company_settings(), **old_settings, **settings_patch}
    company.settings = new_settings
    company.save(update_fields=["settings", "updated_at"])

    log_action(
        company=company,
        actor=actor,
        action="company.settings_updated",
        entity_type="Company",
        entity_id=str(company.pk),
        old_values=old_settings,
        new_values=new_settings,
        reason=reason or "تحديث إعدادات الشركة",
    )
    return company
```

---
## `apps/tenants/admin.py`

**الشرح:** تسجيل نموذج `Company` في لوحة Django Admin.

```python
from django.contrib import admin

from apps.tenants.models import Company


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "is_active", "created_at")
    list_filter = ("is_active",)
    search_fields = ("name", "slug")
```

---
## `apps/accounts/__init__.py`

**الشرح:** تطبيق الحسابات والصلاحيات (`apps.accounts`).

```python
"""Accounts & RBAC domain app."""
```

---
## `apps/accounts/apps.py`

**الشرح:** إعدادات تطبيق `AccountsConfig`.

```python
from django.apps import AppConfig


class AccountsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.accounts"
    verbose_name = "الحسابات والصلاحيات"
```

---
## `apps/accounts/models.py`

**الشرح:** نموذج المستخدم المخصص `User` المرتبط بـ `Company` وأدوار `UserRole` (`data_entry`, `reviewer`, `owner`) وخصائص المساعدة (`can_approve`, `can_view_management`).

```python
"""Custom User model with tenant binding and RBAC roles."""

from django.contrib.auth.models import AbstractUser
from django.db import models


class UserRole(models.TextChoices):
    DATA_ENTRY = "data_entry", "مدخل بيانات"
    REVIEWER = "reviewer", "مراجع / محاسب"
    OWNER = "owner", "مالك / مدير"


class User(AbstractUser):
    """Tenant-bound user with explicit RBAC role."""

    company = models.ForeignKey(
        "tenants.Company",
        verbose_name="الشركة",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        db_index=True,
        related_name="users",
    )
    role = models.CharField(
        "الدور الوظيفي",
        max_length=20,
        choices=UserRole.choices,
        default=UserRole.DATA_ENTRY,
        db_index=True,
    )
    full_name_ar = models.CharField("الاسم الكامل", max_length=150, blank=True)

    class Meta:
        verbose_name = "مستخدم"
        verbose_name_plural = "المستخدمون"

    def __str__(self) -> str:
        display = self.full_name_ar or self.username
        if self.company_id:
            return f"{display} ({self.get_role_display()})"
        return display

    @property
    def display_name(self) -> str:
        return self.full_name_ar or self.get_full_name() or self.username

    @property
    def is_data_entry(self) -> bool:
        return self.role == UserRole.DATA_ENTRY

    @property
    def is_reviewer(self) -> bool:
        return self.role == UserRole.REVIEWER

    @property
    def is_owner(self) -> bool:
        return self.role == UserRole.OWNER

    @property
    def can_approve(self) -> bool:
        return self.role in (UserRole.REVIEWER, UserRole.OWNER)

    @property
    def can_view_management(self) -> bool:
        return self.role == UserRole.OWNER
```

---
## `apps/accounts/services.py`

**الشرح:** خدمة `create_tenant_user()` لإنشاء مستخدم مرتبط بشركة (بصلاحية المالك فقط) مع التوثيق في `AuditLog`.

```python
"""Service layer for tenant user creation and RBAC management."""

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction

from apps.accounts.models import User, UserRole
from apps.audit.services import log_action
from apps.tenants.models import Company


@transaction.atomic
def create_tenant_user(
    *,
    company: Company,
    username: str,
    password: str,
    role: str = UserRole.DATA_ENTRY,
    full_name_ar: str = "",
    email: str = "",
    actor: User | None = None,
) -> User:
    """
    Create a user bound to `company`.

    When `actor` is provided, only an `owner` of the same company may create users.
    `actor=None` is reserved for initial system/CLI provisioning.
    """
    if actor is not None:
        if actor.company_id != company.pk or actor.role != UserRole.OWNER:
            raise PermissionDenied("فقط مالك الشركة يمكنه إضافة مستخدمين للشركة.")

    if role not in UserRole.values:
        raise ValidationError(f"دور وظيفي غير صالح: {role}")

    user = User.objects.create_user(
        username=username,
        password=password,
        email=email,
        company=company,
        role=role,
        full_name_ar=full_name_ar,
    )

    log_action(
        company=company,
        actor=actor,
        action="user.created",
        entity_type="User",
        entity_id=str(user.pk),
        old_values={},
        new_values={
            "username": user.username,
            "role": user.role,
            "full_name_ar": user.full_name_ar,
        },
        reason="إنشاء حساب مستخدم جديد",
    )
    return user
```

---
## `apps/accounts/forms.py`

**الشرح:** `ArabicAuthenticationForm`: نموذج تسجيل الدخول بوسوم وتنبيهات عربية.

```python
"""Arabic-localized authentication forms."""

from django import forms
from django.contrib.auth.forms import AuthenticationForm


class ArabicAuthenticationForm(AuthenticationForm):
    """Authentication form with Arabic labels and RTL-friendly attributes."""

    username = forms.CharField(
        label="اسم المستخدم",
        widget=forms.TextInput(
            attrs={
                "autofocus": True,
                "class": "form-input",
                "placeholder": "أدخل اسم المستخدم",
                "autocomplete": "username",
            }
        ),
    )
    password = forms.CharField(
        label="كلمة المرور",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "class": "form-input",
                "placeholder": "أدخل كلمة المرور",
                "autocomplete": "current-password",
            }
        ),
    )

    error_messages = {
        "invalid_login": "اسم المستخدم أو كلمة المرور غير صحيحة. يرجى التأكد والمحاولة مرة أخرى.",
        "inactive": "هذا الحساب غير نشط. تواصل مع مدير النظام.",
    }
```

---
## `apps/accounts/views.py`

**الشرح:** عروض `ArabicLoginView` و`ArabicLogoutView`.

```python
"""Authentication views."""

from django.contrib.auth.views import LoginView, LogoutView

from apps.accounts.forms import ArabicAuthenticationForm


class ArabicLoginView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = ArabicAuthenticationForm
    redirect_authenticated_user = True


class ArabicLogoutView(LogoutView):
    http_method_names = ["post"]
```

---
## `apps/accounts/urls.py`

**الشرح:** مسارات `/accounts/login/` و`/accounts/logout/`.

```python
"""Accounts URL routing."""

from django.urls import path

from apps.accounts.views import ArabicLoginView, ArabicLogoutView

app_name = "accounts"

urlpatterns = [
    path("login/", ArabicLoginView.as_view(), name="login"),
    path("logout/", ArabicLogoutView.as_view(), name="logout"),
]
```

---
## `apps/accounts/admin.py`

**الشرح:** تسجيل `User` في لوحة Django Admin مع حقول الشركة والدور.

```python
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from apps.accounts.models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("username", "full_name_ar", "company", "role", "is_active")
    list_filter = ("role", "company", "is_active")
    fieldsets = BaseUserAdmin.fieldsets + (
        ("بيانات الشركة والصلاحيات", {"fields": ("company", "role", "full_name_ar")}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ("بيانات الشركة والصلاحيات", {"fields": ("company", "role", "full_name_ar")}),
    )
```

---
## `apps/audit/__init__.py`

**الشرح:** تطبيق سجل التدقيق غير القابل للتعديل (`apps.audit`).

```python
"""Immutable AuditLog domain app."""
```

---
## `apps/audit/apps.py`

**الشرح:** إعدادات تطبيق `AuditConfig`.

```python
from django.apps import AppConfig


class AuditConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.audit"
    verbose_name = "سجل التدقيق"
```

---
## `apps/audit/models.py`

**الشرح:** نموذج `AuditLog` و`ImmutableAuditQuerySet`: يمنع `save()` على السجلات الموجودة، ويمنع `delete()` و`update()` نهائياً.

```python
"""Immutable tenant-scoped AuditLog model."""

from typing import Any

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.core.models import TenantScopedModel
from apps.tenants.managers import TenantQuerySet, TenantScopedManager, TenantUnscopedManager


class ImmutableAuditQuerySet(TenantQuerySet):
    """QuerySet that blocks bulk updates and bulk deletes on AuditLog."""

    def update(self, **kwargs: Any) -> int:
        raise ValidationError("سجل التدقيق غير قابل للتعديل.")

    def delete(self) -> tuple[int, dict[str, int]]:
        raise ValidationError("سجل التدقيق غير قابل للحذف.")


class ImmutableAuditManager(TenantScopedManager):
    queryset_class = ImmutableAuditQuerySet


class ImmutableAuditUnscopedManager(TenantUnscopedManager):
    def get_queryset(self) -> ImmutableAuditQuerySet:
        return ImmutableAuditQuerySet(self.model, using=self._db)


class AuditLog(TenantScopedModel):
    """
    Append-only, immutable audit trail for all sensitive actions.

    Cannot be updated or deleted once persisted.
    """

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="المستخدم",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="audit_logs",
    )
    action = models.CharField("الإجراء", max_length=100, db_index=True)
    entity_type = models.CharField("نوع الكيان", max_length=100, db_index=True)
    entity_id = models.CharField("معرّف الكيان", max_length=64, db_index=True)
    old_values = models.JSONField("القيم السابقة", default=dict, blank=True)
    new_values = models.JSONField("القيم الجديدة", default=dict, blank=True)
    reason = models.TextField("السبب", blank=True)
    ip_address = models.GenericIPAddressField("عنوان IP", null=True, blank=True)

    objects = ImmutableAuditManager()
    unscoped_objects = ImmutableAuditUnscopedManager()

    class Meta:
        verbose_name = "سجل تدقيق"
        verbose_name_plural = "سجل التدقيق"
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["company", "-created_at"]),
            models.Index(fields=["company", "entity_type", "entity_id"]),
        ]

    def __str__(self) -> str:
        return f"[{self.company_id}] {self.action} ({self.entity_type}:{self.entity_id})"

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.pk is not None and AuditLog.unscoped_objects.filter(pk=self.pk).exists():
            raise ValidationError("لا يمكن تعديل سجل التدقيق بعد إنشائه.")
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        raise ValidationError("لا يمكن حذف سجل التدقيق.")
```

---
## `apps/audit/services.py`

**الشرح:** خدمة `log_action()` لتسجيل الأحداث الحساسة مع التحقق من تطابق شركة المستخدم.

```python
"""Service layer for recording immutable audit log entries."""

from typing import TYPE_CHECKING, Any

from apps.audit.models import AuditLog
from apps.tenants.models import Company

if TYPE_CHECKING:
    from apps.accounts.models import User


def log_action(
    *,
    company: Company,
    actor: "User | None",
    action: str,
    entity_type: str,
    entity_id: str,
    old_values: dict[str, Any] | None = None,
    new_values: dict[str, Any] | None = None,
    reason: str = "",
    ip_address: str | None = None,
) -> AuditLog:
    """Create an immutable AuditLog entry scoped to `company`."""
    if actor is not None and actor.company_id is not None and actor.company_id != company.pk:
        raise ValueError("لا يمكن تسجيل إجراء لمستخدم من شركة أخرى.")

    return AuditLog.unscoped_objects.create(
        company=company,
        actor=actor,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        old_values=old_values or {},
        new_values=new_values or {},
        reason=reason,
        ip_address=ip_address,
    )
```

---
## `apps/audit/views.py`

**الشرح:** عروض `audit_log_list` و`audit_log_export` (للمالك فقط وبعزل كامل على مستوى الشركة).

```python
"""Audit log views (Owner only, strictly tenant-scoped)."""

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render

from apps.accounts.models import UserRole
from apps.audit.models import AuditLog
from apps.core.context_processors import get_ui_lang
from apps.core.exports import build_xlsx_response
from apps.core.permissions import require_roles


@require_roles(UserRole.OWNER)
def audit_log_list(request: HttpRequest) -> HttpResponse:
    """Display recent immutable audit entries for the authenticated owner's company."""
    logs = AuditLog.objects.for_tenant(request.tenant).select_related("actor")[:100]
    return render(
        request,
        "audit/audit_log_list.html",
        {
            "active_nav": "audit",
            "logs": logs,
        },
    )


@require_roles(UserRole.OWNER)
def audit_log_export(request: HttpRequest) -> HttpResponse:
    """Export tenant audit log entries to Excel (.xlsx) — owner only."""
    is_en = get_ui_lang(request) == "en"
    logs = AuditLog.objects.for_tenant(request.tenant).select_related("actor")[:500]
    headers = (
        ["Timestamp", "Actor", "Action", "Entity Type", "Entity ID", "Reason"]
        if is_en
        else ["التاريخ والوقت", "المستخدم", "الإجراء", "نوع الكيان", "المعرّف", "السبب"]
    )
    rows = [
        [
            log.created_at.strftime("%Y-%m-%d %H:%M"),
            log.actor.display_name if log.actor else "System",
            log.action,
            log.entity_type,
            log.entity_id,
            log.reason,
        ]
        for log in logs
    ]
    return build_xlsx_response(
        filename=f"audit-log-{request.tenant.slug}.xlsx",
        sheets=[("Audit Log" if is_en else "سجل التدقيق", headers, rows)],
        rtl=not is_en,
    )
```

---
## `apps/audit/urls.py`

**الشرح:** مسارات `/audit/` و`/audit/export/`.

```python
"""Audit URL routing."""

from django.urls import path

from apps.audit.views import audit_log_export, audit_log_list

app_name = "audit"

urlpatterns = [
    path("", audit_log_list, name="list"),
    path("export/", audit_log_export, name="export"),
]
```

---
## `apps/audit/admin.py`

**الشرح:** عرض `AuditLog` للقراءة فقط في Django Admin (منع الإضافة والتعديل والحذف).

```python
from django.contrib import admin
from django.http import HttpRequest

from apps.audit.models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "company", "actor", "action", "entity_type", "entity_id")
    list_filter = ("company", "action", "entity_type")
    search_fields = ("entity_id", "reason", "actor__username")
    readonly_fields = (
        "company",
        "actor",
        "action",
        "entity_type",
        "entity_id",
        "old_values",
        "new_values",
        "reason",
        "ip_address",
        "created_at",
        "updated_at",
    )

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    def has_change_permission(self, request: HttpRequest, obj: object = None) -> bool:
        return False

    def has_delete_permission(self, request: HttpRequest, obj: object = None) -> bool:
        return False
```

---
