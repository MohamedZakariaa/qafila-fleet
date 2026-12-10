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
        (
            t
            for t in Truck.objects.for_tenant(request.tenant).select_related("driver")
            if t.remaining_service_km is not None
        ),
        key=lambda t: t.remaining_service_km or 0,
    )
    overdue_count = sum(1 for t in trucks if (t.remaining_service_km or 0) < 0)
    near_count = sum(1 for t in trucks if 0 <= (t.remaining_service_km or 0) < 1500)
    ok_count = sum(1 for t in trucks if (t.remaining_service_km or 0) >= 1500)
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


@require_roles(UserRole.REVIEWER, UserRole.OWNER)
def maintenance_export(request: HttpRequest) -> HttpResponse:
    """Export truck maintenance schedule to Excel (.xlsx)."""
    is_en = get_ui_lang(request) == "en"
    trucks = sorted(
        (
            t
            for t in Truck.objects.for_tenant(request.tenant).select_related("driver")
            if t.remaining_service_km is not None
        ),
        key=lambda t: t.remaining_service_km or 0,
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
