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
from apps.operations.forms import (
    ExpenseForm,
    FuelRecordForm,
    OdometerReadingForm,
    RevenueEntryForm,
)
from apps.operations.models import Expense, FuelRecord, OdometerReading, RevenueEntry
from apps.operations.services import (
    approve_entry,
    create_expense,
    create_fuel_record,
    create_odometer_reading,
    create_revenue_entry,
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
                    if rec.original_payload.get("odometer_rollback_warning"):
                        messages.warning(
                            request,
                            "تنبيه: قراءة العداد أقل من آخر قراءة معتمدة (حُفظت كمسودة بأثر رجعي).",
                        )
                    if rec.original_payload.get("over_tank_warning"):
                        messages.warning(
                            request,
                            "تنبيه: كمية الوقود أكبر من سعة خزان الشاحنة (حُفظت كمسودة للمراجعة).",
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
                    if rec.original_payload.get("odometer_rollback_warning"):
                        messages.warning(
                            request,
                            "تنبيه: قراءة العداد أقل من آخر قراءة معتمدة (حُفظت كمسودة بأثر رجعي).",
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
    fuel_vendors = (
        FuelRecord.objects.for_tenant(request.tenant)
        .exclude(vendor_name="")
        .values_list("vendor_name", flat=True)
        .distinct()
    )
    exp_vendors = (
        Expense.objects.for_tenant(request.tenant)
        .exclude(vendor_name="")
        .values_list("vendor_name", flat=True)
        .distinct()
    )
    vendor_suggestions = sorted(set(fuel_vendors) | set(exp_vendors))

    return render(
        request,
        "core/operations_home.html",
        {
            "active_nav": "operations",
            "entry_type": entry_type,
            "form": active_form,
            "vendor_suggestions": vendor_suggestions,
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
    q = request.GET.get("q", "").strip()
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
                "vendor_name": r.vendor_name,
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
                "vendor_name": "",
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
                "type_label": f"{r.get_department_display()} — {r.get_sub_category_display()}",
                "truck": r.truck,
                "date": r.expense_date,
                "value_label": (
                    f"{'-' if r.entry_direction == 'return' else ''}{r.amount} ج.م "
                    f"({r.get_entry_direction_display()})"
                ),
                "vendor_name": r.vendor_name,
                "has_doc": bool(r.attachment),
                "status": r.status,
                "status_label": r.get_status_display(),
                "created_at": r.created_at,
            }
        )
    for r in RevenueEntry.objects.for_tenant(request.tenant).select_related("truck", "created_by"):
        entries.append(
            {
                "id": r.pk,
                "type_key": "rev",
                "type_label": "إيراد",
                "truck": r.truck,
                "date": r.entry_date,
                "value_label": f"{r.amount} ج.م",
                "vendor_name": "",
                "has_doc": True,
                "status": r.status,
                "status_label": r.get_status_display(),
                "created_at": r.created_at,
            }
        )

    if status_filter == "draft":
        entries = [e for e in entries if e["status"] == AppendOnlyEventModel.Status.DRAFT]
    elif status_filter == "done":
        entries = [e for e in entries if e["status"] != AppendOnlyEventModel.Status.DRAFT]

    if q:
        ql = q.lower()
        entries = [
            e
            for e in entries
            if ql in str(e["vendor_name"]).lower()
            or (e["truck"] is not None and ql in e["truck"].code.lower())
        ]

    entries.sort(key=lambda e: str(e["created_at"]), reverse=True)

    return render(
        request,
        "operations/review_list.html",
        {
            "active_nav": "review",
            "entries": entries,
            "status_filter": status_filter,
            "q": q,
        },
    )


@require_roles(UserRole.REVIEWER, UserRole.OWNER)
def revenue_entry_list(request: HttpRequest) -> HttpResponse:
    """Manual Revenue Entry view (reviewer & owner only; 403 for data_entry)."""
    form = RevenueEntryForm(company=request.tenant)
    if request.method == "POST":
        form = RevenueEntryForm(request.POST, company=request.tenant)
        if form.is_valid():
            try:
                rev = create_revenue_entry(
                    company=request.tenant,
                    actor=request.user,
                    **form.cleaned_data,
                )
                messages.success(request, f"تم حفظ الإيراد كمسودة (#{rev.pk}).")
                return redirect("operations:revenue")
            except ValidationError as exc:
                messages.error(request, "; ".join(exc.messages))

    revenues = RevenueEntry.objects.for_tenant(request.tenant).select_related("truck")[:50]
    return render(
        request,
        "operations/revenue_list.html",
        {
            "active_nav": "revenue",
            "form": form,
            "revenues": revenues,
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
                r.vendor_name,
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
                r.vendor_name,
                r.get_status_display(),
            ]
        )

    headers = (
        ["ID", "Truck", "Type", "Date", "Odometer (km)", "Liters", "Amount", "Vendor", "Status"]
        if is_en
        else [
            "الرقم",
            "الشاحنة",
            "النوع",
            "التاريخ",
            "العداد (كم)",
            "اللترات",
            "القيمة",
            "الجهة / المحطة",
            "الحالة",
        ]
    )
    return build_xlsx_response(
        filename=f"entries-{request.tenant.slug}.xlsx",
        sheets=[("Entries" if is_en else "الحركات", headers, rows)],
        rtl=not is_en,
    )
