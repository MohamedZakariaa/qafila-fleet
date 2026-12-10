"""Four core deterministic alert rules (pure functions, tenant-scoped)."""

from datetime import timedelta
from decimal import Decimal
from typing import Any

from django.utils import timezone

from apps.alerts.models import Alert
from apps.core.models import AppendOnlyEventModel
from apps.fleet.models import Truck
from apps.operations.models import EntryDirection, Expense, FuelRecord, OdometerReading
from apps.tenants.models import Company

Candidate = dict[str, Any]


def check_fuel_over_tank(company: Company) -> list[Candidate]:
    """Rule 1: Fuel fill liters exceed the truck's configured tank capacity."""
    results: list[Candidate] = []
    fuels = (
        FuelRecord.objects.for_tenant(company)
        .filter(
            status__in=[AppendOnlyEventModel.Status.DRAFT, AppendOnlyEventModel.Status.APPROVED]
        )
        .select_related("truck")
    )

    for f in fuels:
        cap = f.truck.tank_capacity_liters or 600
        if f.liters > cap:
            excess_liters = f.liters - Decimal(cap)
            est_exposure = (
                (f.amount * excess_liters / f.liters).quantize(Decimal("0.01"))
                if f.liters > 0
                else Decimal("0.00")
            )
            results.append(
                {
                    "rule": Alert.Rule.FUEL_OVER_TANK,
                    "truck": f.truck,
                    "severity": Alert.Severity.HIGH,
                    "why": (
                        f"تفويلة #{f.pk} بكمية {f.liters} لتر تتجاوز سعة خزان "
                        f"الشاحنة {f.truck.code} ({cap} لتر)."
                    ),
                    "data_json": {
                        "fuel_record_id": f.pk,
                        "liters": str(f.liters),
                        "tank_capacity": cap,
                    },
                    "action_text": "راجع إيصال المحطة وقراءة العداد قبل الاعتماد",
                    "exposure_amount": est_exposure,
                    "dedup_key": f"fuel_over_tank:{f.pk}",
                }
            )
    return results


def check_fuel_variance(company: Company) -> list[Candidate]:
    """Rule 2: Truck actual km/L drops below its usual_km_per_liter by > fuel_variance_pct."""
    results: list[Candidate] = []
    variance_pct = company.get_decimal_setting("fuel_variance_pct", "15")
    min_ratio = Decimal("1.00") - (variance_pct / Decimal("100"))
    today = timezone.localdate()
    since = today - timedelta(days=30)

    trucks = Truck.objects.for_tenant(company).filter(unit_type=Truck.UnitType.TRUCK)
    for truck in trucks:
        if not truck.usual_km_per_liter or truck.usual_km_per_liter <= 0:
            continue
        fuels = list(
            FuelRecord.objects.for_tenant(company).filter(
                truck=truck,
                status=AppendOnlyEventModel.Status.APPROVED,
                fill_date__range=(since, today),
            )
        )
        odos = list(
            OdometerReading.objects.for_tenant(company).filter(
                truck=truck,
                status=AppendOnlyEventModel.Status.APPROVED,
                reading_date__range=(since, today),
            )
        )
        readings = [f.odometer_km for f in fuels] + [o.odometer_km for o in odos]
        total_liters = sum((f.liters for f in fuels), Decimal("0"))
        total_amt = sum((f.amount for f in fuels), Decimal("0"))
        if len(readings) < 2 or total_liters <= 0:
            continue
        dist = max(readings) - min(readings)
        if dist <= 0:
            continue

        actual_kml = (Decimal(dist) / total_liters).quantize(Decimal("0.01"))
        threshold_kml = (truck.usual_km_per_liter * min_ratio).quantize(Decimal("0.01"))
        if actual_kml < threshold_kml:
            expected_liters = Decimal(dist) / truck.usual_km_per_liter
            excess_ratio = (
                (total_liters - expected_liters) / total_liters
                if total_liters > expected_liters
                else Decimal("0")
            )
            exposure = (total_amt * excess_ratio).quantize(Decimal("0.01"))
            results.append(
                {
                    "rule": Alert.Rule.FUEL_VARIANCE,
                    "truck": truck,
                    "severity": Alert.Severity.HIGH,
                    "why": (
                        f"شاحنة {truck.code}: استهلاك الوقود {actual_kml} كم/لتر "
                        f"أقل من المعتاد ({truck.usual_km_per_liter} كم/لتر) "
                        f"بنسبة تتجاوز {variance_pct}%."
                    ),
                    "data_json": {
                        "actual_km_per_liter": str(actual_kml),
                        "usual_km_per_liter": str(truck.usual_km_per_liter),
                        "distance_km": dist,
                        "liters": str(total_liters),
                    },
                    "action_text": "افحص فواتير الوقود وحالة المحرك أو تسريب السولار",
                    "exposure_amount": exposure,
                    "dedup_key": f"fuel_variance:{truck.pk}:{today:%Y-%m}",
                }
            )
    return results


def check_large_expense_no_doc(company: Company) -> list[Candidate]:
    """Rule 3: Expense >= large_expense_approval_limit with no supporting attachment."""
    results: list[Candidate] = []
    limit = company.get_decimal_setting("large_expense_approval_limit", "5000")
    expenses = (
        Expense.objects.for_tenant(company)
        .filter(
            status__in=[AppendOnlyEventModel.Status.DRAFT, AppendOnlyEventModel.Status.APPROVED],
            entry_direction=EntryDirection.EXPENSE,
            amount__gte=limit,
        )
        .select_related("truck")
    )

    for exp in expenses:
        if exp.attachment:
            continue
        results.append(
            {
                "rule": Alert.Rule.LARGE_EXPENSE_NO_DOC,
                "truck": exp.truck,
                "severity": Alert.Severity.HIGH,
                "why": (
                    f"مصروف #{exp.pk} بقيمة {exp.amount} ج.م ({exp.get_department_display()}) "
                    f"يتجاوز حد الاعتماد ({limit} ج.م) بدون مستند مرفق."
                ),
                "data_json": {
                    "expense_id": exp.pk,
                    "amount": str(exp.amount),
                    "limit": str(limit),
                },
                "action_text": "اطلب صورة الفاتورة قبل اعتماد المصروف",
                "exposure_amount": exp.amount,
                "dedup_key": f"large_exp_no_doc:{exp.pk}",
            }
        )
    return results


def check_stale_odometer(company: Company) -> list[Candidate]:
    """Rule 4: Active truck with no odometer/fuel reading for >= missing_data_days_threshold."""
    results: list[Candidate] = []
    days_threshold = company.get_int_setting("missing_data_days_threshold", 2)
    today = timezone.localdate()
    cutoff = today - timedelta(days=days_threshold)

    trucks = Truck.objects.for_tenant(company).filter(unit_type=Truck.UnitType.TRUCK)
    for truck in trucks:
        latest_odo = (
            OdometerReading.objects.for_tenant(company)
            .filter(truck=truck)
            .exclude(status=AppendOnlyEventModel.Status.REVERSED)
            .order_by("-reading_date")
            .values_list("reading_date", flat=True)
            .first()
        )
        latest_fuel = (
            FuelRecord.objects.for_tenant(company)
            .filter(truck=truck)
            .exclude(status=AppendOnlyEventModel.Status.REVERSED)
            .order_by("-fill_date")
            .values_list("fill_date", flat=True)
            .first()
        )
        dates = [d for d in (latest_odo, latest_fuel) if d is not None]
        if not dates:
            days_missing = days_threshold
            why = f"شاحنة {truck.code}: لم تُسجّل أي قراءة عداد حتى الآن."
        else:
            last_date = max(dates)
            if last_date > cutoff:
                continue
            days_missing = (today - last_date).days
            why = (
                f"شاحنة {truck.code}: لا توجد قراءة عداد منذ {days_missing} أيام "
                f"(آخر قراءة {last_date})."
            )

        results.append(
            {
                "rule": Alert.Rule.STALE_ODOMETER,
                "truck": truck,
                "severity": Alert.Severity.MEDIUM,
                "why": why,
                "data_json": {"days_missing": days_missing, "threshold": days_threshold},
                "action_text": "تواصل مع السائق أو مدخل البيانات لتسجيل قراءة العداد",
                "exposure_amount": Decimal("0.00"),
                "dedup_key": f"stale_odo:{truck.pk}:{today:%Y-%m-%d}",
            }
        )
    return results
