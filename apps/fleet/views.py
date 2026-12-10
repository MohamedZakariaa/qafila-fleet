"""Fleet views: Truck & Driver list and creation forms."""

from django.contrib import messages
from django.db.models import Q
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from apps.accounts.models import UserRole
from apps.core.context_processors import get_ui_lang
from apps.core.exports import build_xlsx_response
from apps.core.permissions import require_roles
from apps.fleet.forms import DriverForm, TruckForm, TruckUpdateForm
from apps.fleet.models import Driver, Truck
from apps.fleet.services import create_driver, create_truck, import_trucks_from_xlsx, update_truck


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
        elif action == "import_excel":
            excel_file = request.FILES.get("excel_file")
            if not excel_file:
                messages.error(request, "يرجى اختيار ملف Excel (.xlsx) أولاً.")
            else:
                try:
                    created, skipped = import_trucks_from_xlsx(
                        company=request.tenant,
                        actor=request.user,
                        file_obj=excel_file,
                    )
                    messages.success(
                        request,
                        f"تم استيراد {created} شاحنة بنجاح (تم تخطي {skipped} مكرر/فارغ).",
                    )
                except Exception:
                    messages.error(
                        request, "تعذر قراءة ملف Excel. تأكد من استخدام النموذج القياسي."
                    )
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

    trucks_qs = Truck.objects.for_tenant(request.tenant).select_related("driver")
    q = request.GET.get("q", "").strip()
    if q:
        trucks_qs = trucks_qs.filter(
            Q(code__icontains=q)
            | Q(plate_number__icontains=q)
            | Q(model_name__icontains=q)
            | Q(driver__name__icontains=q)
        )
    status_filter = request.GET.get("status", "all")
    if status_filter in (Truck.Status.ACTIVE, Truck.Status.FOLLOWUP, Truck.Status.ACTION):
        trucks_qs = trucks_qs.filter(status=status_filter)

    unit_type_filter = request.GET.get("unit_type", "all")
    if unit_type_filter in (Truck.UnitType.TRUCK, Truck.UnitType.TRAILER):
        trucks_qs = trucks_qs.filter(unit_type=unit_type_filter)

    warn_days = request.tenant.get_int_setting("document_expiry_warning_days", 30)
    trucks = list(trucks_qs)
    for t in trucks:
        t.doc_state = t.document_expiry_state(warning_days=warn_days)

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
            "unit_type_filter": unit_type_filter,
        },
    )


@require_roles(UserRole.REVIEWER, UserRole.OWNER)
def fleet_export(request: HttpRequest) -> HttpResponse:
    """Export tenant trucks to Excel (.xlsx)."""
    is_en = get_ui_lang(request) == "en"
    trucks = Truck.objects.for_tenant(request.tenant).select_related("driver")
    headers = (
        [
            "Code",
            "Unit Type",
            "Plate",
            "Model",
            "Driver",
            "Odometer (km)",
            "Usual km/L",
            "Next Service (km)",
            "License Expiry",
            "Insurance Expiry",
        ]
        if is_en
        else [
            "الكود",
            "نوع الوحدة",
            "اللوحة",
            "الموديل",
            "السائق",
            "العداد (كم)",
            "كم/لتر المعتاد",
            "الصيانة القادمة",
            "انتهاء الترخيص",
            "انتهاء التأمين",
        ]
    )
    rows = [
        [
            t.code,
            t.get_unit_type_display(),
            t.plate_number,
            t.model_name,
            t.driver.name if t.driver else "",
            t.current_odometer if t.current_odometer is not None else "",
            float(t.usual_km_per_liter) if t.usual_km_per_liter is not None else "",
            t.next_service_odometer if t.next_service_odometer is not None else "",
            str(t.license_expiry_date or ""),
            str(t.insurance_expiry_date or ""),
        ]
        for t in trucks
    ]
    return build_xlsx_response(
        filename=f"fleet-trucks-{request.tenant.slug}.xlsx",
        sheets=[("Trucks" if is_en else "الشاحنات", headers, rows)],
        rtl=not is_en,
    )


@require_roles(UserRole.DATA_ENTRY, UserRole.REVIEWER, UserRole.OWNER)
def truck_detail(request: HttpRequest, truck_id: int) -> HttpResponse:
    """View and edit a single tenant truck (including assigned driver)."""
    truck = get_object_or_404(
        Truck.objects.for_tenant(request.tenant).select_related("driver"),
        pk=truck_id,
    )
    form = TruckUpdateForm(instance=truck, company=request.tenant)

    if request.method == "POST":
        form = TruckUpdateForm(request.POST, instance=truck, company=request.tenant)
        if form.is_valid():
            update_truck(
                company=request.tenant,
                actor=request.user,
                truck=truck,
                **form.cleaned_data,
            )
            messages.success(request, f"تم تحديث بيانات الشاحنة: {truck.code}")
            return redirect("fleet:list")

    return render(
        request,
        "fleet/truck_detail.html",
        {
            "active_nav": "fleet",
            "truck": truck,
            "form": form,
        },
    )


@require_roles(UserRole.DATA_ENTRY, UserRole.REVIEWER, UserRole.OWNER)
def fleet_import_template(request: HttpRequest) -> HttpResponse:
    """Download a ready-to-fill Excel template for bulk truck & driver import."""
    is_en = get_ui_lang(request) == "en"
    headers = (
        [
            "Code",
            "Plate",
            "Model",
            "Driver",
            "Tank Capacity (L)",
            "Usual km/L",
            "Current Odometer",
            "Next Service Odometer",
        ]
        if is_en
        else [
            "كود الشاحنة",
            "رقم اللوحة",
            "الموديل",
            "اسم السائق",
            "سعة الخزان (لتر)",
            "معدل كم/لتر",
            "العداد الحالي",
            "الصيانة القادمة",
        ]
    )
    sample = [["TR-201", "س ط ن 1234", "Mercedes Actros", "محمد علي", 600, 2.80, 150000, 160000]]
    return build_xlsx_response(
        filename="fleet-import-template.xlsx",
        sheets=[("Template" if is_en else "نموذج الشاحنات", headers, sample)],
        rtl=not is_en,
    )
