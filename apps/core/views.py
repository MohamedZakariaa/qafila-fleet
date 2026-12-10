"""Core views: health check, language toggle, and Operations/Management dashboards."""

from datetime import date, timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import connection
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme

from apps.accounts.models import UserRole
from apps.alerts.models import Alert
from apps.core.context_processors import get_ui_lang
from apps.core.demo_service import load_demo_data
from apps.core.exports import build_xlsx_response
from apps.core.kpi_service import compute_data_quality, compute_fleet_kpis
from apps.core.models import AppendOnlyEventModel
from apps.core.permissions import require_roles
from apps.fleet.models import Truck
from apps.operations.models import Expense, FuelRecord, OdometerReading, RevenueEntry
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
    """Route authenticated users to Management View (owner/reviewer) or Operations View."""
    if request.user.role in (UserRole.OWNER, UserRole.REVIEWER):
        return redirect("core:management_home")
    return redirect("core:operations_home")


@require_roles(UserRole.DATA_ENTRY, UserRole.REVIEWER, UserRole.OWNER)
def operations_home(request: HttpRequest) -> HttpResponse:
    """Desktop-first Operations View for daily data entry (Fuel/Odometer/Expense)."""
    return operations_entry(request)


def _parse_period_range(request: HttpRequest) -> tuple[date, date, str]:
    today = timezone.localdate()
    preset = request.GET.get("preset", "").strip()
    if preset == "today":
        return today, today, "today"
    if preset == "week":
        return today - timedelta(days=6), today, "week"
    if preset == "month":
        return today.replace(day=1), today, "month"

    default_start = today.replace(day=1)
    raw_start = request.GET.get("start_date", "").strip()
    raw_end = request.GET.get("end_date", "").strip()
    if not raw_start and not raw_end:
        return default_start, today, "month"
    try:
        start_date = date.fromisoformat(raw_start) if raw_start else default_start
    except ValueError:
        start_date = default_start
    try:
        end_date = date.fromisoformat(raw_end) if raw_end else today
    except ValueError:
        end_date = today
    if start_date > end_date:
        start_date, end_date = end_date, start_date
    return start_date, end_date, "custom"


@require_roles(UserRole.REVIEWER, UserRole.OWNER)
def load_demo_view(request: HttpRequest) -> HttpResponse:
    """Load realistic sample fleet & P&L data for client demos."""
    if request.method == "POST":
        count = load_demo_data(company=request.tenant, actor=request.user)
        if count:
            messages.success(
                request,
                f"تم تشغيل البيانات التجريبية بنجاح ({count} شاحنات مع حركات ومؤشرات معتمدة).",
            )
        else:
            messages.info(request, "توجد شاحنات مسجلة بالفعل لهذه الشركة.")
    return redirect("core:management_home")


@require_roles(UserRole.REVIEWER, UserRole.OWNER)
def management_home(request: HttpRequest) -> HttpResponse:
    """Management Dashboard with P&L Waterfall, Efficiency KPIs, and Action Center."""
    start_date, end_date, active_preset = _parse_period_range(request)
    kpi_data = compute_fleet_kpis(
        company=request.tenant,
        start_date=start_date,
        end_date=end_date,
    )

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
        + RevenueEntry.objects.for_tenant(request.tenant)
        .filter(status=AppendOnlyEventModel.Status.DRAFT)
        .count()
    )
    overdue_maint = sum(
        1 for t in trucks if t.remaining_service_km is not None and t.remaining_service_km < 0
    )
    near_maint = sum(
        1
        for t in trucks
        if t.remaining_service_km is not None and 0 <= t.remaining_service_km < 1500
    )
    sorted_trucks = sorted(
        (t for t in trucks if t.remaining_service_km is not None),
        key=lambda t: t.remaining_service_km or 0,
    )

    return render(
        request,
        "core/management_home.html",
        {
            "active_nav": "management",
            "active_preset": active_preset,
            "company_settings": request.tenant.settings,
            "trucks": trucks,
            "sorted_trucks": sorted_trucks[:4],
            "pending_count": pending_count,
            "overdue_maint": overdue_maint,
            "near_maint": near_maint,
            "total_alerts": overdue_maint + pending_count + len(kpi_data["alerts"]),
            "kpi": kpi_data,
        },
    )


@require_roles(UserRole.REVIEWER, UserRole.OWNER)
def management_export(request: HttpRequest) -> HttpResponse:
    """Export Overview workbook (Trucks + P&L) — reviewer or owner only."""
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


@require_roles(UserRole.REVIEWER, UserRole.OWNER)
def data_quality_view(request: HttpRequest) -> HttpResponse:
    """Data Quality report (missing readings, missing docs, odometer rollbacks)."""
    dq = compute_data_quality(company=request.tenant)
    return render(
        request,
        "core/data_quality.html",
        {
            "active_nav": "quality",
            "dq": dq,
        },
    )


@require_roles(UserRole.REVIEWER, UserRole.OWNER)
def daily_report_view(request: HttpRequest) -> HttpResponse:
    """Daily Owner Summary Report."""
    today = timezone.localdate()
    kpi_today = compute_fleet_kpis(company=request.tenant, start_date=today, end_date=today)
    dq = compute_data_quality(company=request.tenant)
    open_alerts = Alert.objects.for_tenant(request.tenant).filter(status=Alert.Status.OPEN)
    total_exposure = sum((a.exposure_amount for a in open_alerts), 0)
    return render(
        request,
        "core/daily_report.html",
        {
            "active_nav": "daily_report",
            "today": today,
            "kpi": kpi_today,
            "dq": dq,
            "open_alerts_count": open_alerts.count(),
            "total_exposure": total_exposure,
        },
    )
