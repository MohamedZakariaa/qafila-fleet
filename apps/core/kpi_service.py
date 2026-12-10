"""KPI, Operational Efficiency, 5-Department Breakdown & P&L Waterfall Service."""

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from django.utils import timezone

from apps.core.models import AppendOnlyEventModel
from apps.fleet.models import Truck
from apps.maintenance.models import MaintenanceRecord
from apps.operations.models import (
    CostBucket,
    Department,
    EntryDirection,
    Expense,
    FuelRecord,
    OdometerReading,
    RevenueEntry,
)
from apps.tenants.models import Company

ZERO = Decimal("0.00")
HUNDRED = Decimal("100")


def _q2(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"))


def _signed_amount(exp: Expense) -> Decimal:
    return -exp.amount if exp.entry_direction == EntryDirection.RETURN else exp.amount


@dataclass(frozen=True)
class Thresholds:
    max_maintenance_cost_per_km: Decimal
    min_fuel_km_per_liter: Decimal
    max_oc_pct_of_revenue: Decimal
    max_licensing_pct_of_revenue: Decimal
    max_maintenance_pct_of_revenue: Decimal
    min_net_profit_pct: Decimal


def get_tenant_thresholds(company: Company) -> Thresholds:
    return Thresholds(
        max_maintenance_cost_per_km=company.get_decimal_setting(
            "max_maintenance_cost_per_km", "6.00"
        ),
        min_fuel_km_per_liter=company.get_decimal_setting("min_fuel_km_per_liter", "2.50"),
        max_oc_pct_of_revenue=company.get_decimal_setting("max_oc_pct_of_revenue", "50.00"),
        max_licensing_pct_of_revenue=company.get_decimal_setting(
            "max_licensing_pct_of_revenue", "5.00"
        ),
        max_maintenance_pct_of_revenue=company.get_decimal_setting(
            "max_maintenance_pct_of_revenue", "25.00"
        ),
        min_net_profit_pct=company.get_decimal_setting("min_net_profit_pct", "20.00"),
    )


def _compute_pnl_dict(
    *,
    revenue: Decimal,
    oc_fuel: Decimal,
    oc_salaries: Decimal,
    oc_transport: Decimal,
    licensing: Decimal,
    maintenance: Decimal,
    thresholds: Thresholds,
) -> dict[str, Any]:
    oc = oc_fuel + oc_salaries + oc_transport
    gross_profit = revenue - oc
    net_profit = gross_profit - licensing - maintenance

    has_revenue = revenue > ZERO
    if has_revenue:
        oc_pct = _q2((oc / revenue) * HUNDRED)
        licensing_pct = _q2((licensing / revenue) * HUNDRED)
        maintenance_pct = _q2((maintenance / revenue) * HUNDRED)
        net_profit_pct = _q2((net_profit / revenue) * HUNDRED)
    else:
        oc_pct = None
        licensing_pct = None
        maintenance_pct = None
        net_profit_pct = None

    scale_base = max(revenue, oc + licensing + maintenance, Decimal("1.00"))

    def _bar_w(val: Decimal) -> Decimal:
        if val <= ZERO:
            return ZERO
        return min(HUNDRED, _q2((val / scale_base) * HUNDRED))

    return {
        "has_revenue": has_revenue,
        "revenue": _q2(revenue),
        "oc_fuel": _q2(oc_fuel),
        "oc_salaries": _q2(oc_salaries),
        "oc_transport": _q2(oc_transport),
        "oc": _q2(oc),
        "gross_profit": _q2(gross_profit),
        "licensing": _q2(licensing),
        "maintenance": _q2(maintenance),
        "net_profit": _q2(net_profit),
        "oc_pct": oc_pct,
        "licensing_pct": licensing_pct,
        "maintenance_pct": maintenance_pct,
        "net_profit_pct": net_profit_pct,
        "w_revenue": _bar_w(revenue),
        "w_oc": _bar_w(oc),
        "w_gross": _bar_w(gross_profit),
        "w_licensing": _bar_w(licensing),
        "w_maintenance": _bar_w(maintenance),
        "w_net": _bar_w(net_profit),
        "oc_breach": oc_pct is not None and oc_pct > thresholds.max_oc_pct_of_revenue,
        "licensing_breach": (
            licensing_pct is not None and licensing_pct > thresholds.max_licensing_pct_of_revenue
        ),
        "maintenance_breach": (
            maintenance_pct is not None
            and maintenance_pct > thresholds.max_maintenance_pct_of_revenue
        ),
        "net_profit_breach": (
            net_profit_pct is not None and net_profit_pct < thresholds.min_net_profit_pct
        ),
    }


def compute_fleet_kpis(
    *,
    company: Company,
    start_date: date,
    end_date: date,
) -> dict[str, Any]:
    """
    Compute Fleet & Per-Truck Operational Efficiency KPIs, P&L Waterfall,
    5-Department Spend Breakdown, and Action Center Alerts using approved events only.
    """
    thresholds = get_tenant_thresholds(company)
    approved = AppendOnlyEventModel.Status.APPROVED

    trucks = list(Truck.objects.for_tenant(company).select_related("driver"))
    fuels = list(
        FuelRecord.objects.for_tenant(company).filter(
            status=approved, fill_date__range=(start_date, end_date)
        )
    )
    odos = list(
        OdometerReading.objects.for_tenant(company).filter(
            status=approved, reading_date__range=(start_date, end_date)
        )
    )
    expenses = list(
        Expense.objects.for_tenant(company).filter(
            status=approved, expense_date__range=(start_date, end_date)
        )
    )
    maints = list(
        MaintenanceRecord.objects.for_tenant(company).filter(
            status=approved, service_date__range=(start_date, end_date)
        )
    )
    revenues = list(
        RevenueEntry.objects.for_tenant(company).filter(
            status=approved, entry_date__range=(start_date, end_date)
        )
    )

    alerts: list[dict[str, Any]] = []
    truck_metrics: list[dict[str, Any]] = []
    fleet_distance_total = 0
    fleet_liters_total = Decimal("0")
    warn_days = company.get_int_setting("document_expiry_warning_days", 30)
    today = timezone.localdate()
    warn_cutoff = today + timedelta(days=warn_days)

    for truck in trucks:
        unit_label = "مقطورة" if truck.is_trailer else "شاحنة"
        for doc_label, exp_date in (
            ("الترخيص", truck.license_expiry_date),
            ("التأمين", truck.insurance_expiry_date),
        ):
            if exp_date is None:
                continue
            if exp_date < today:
                days_ago = (today - exp_date).days
                alerts.append(
                    {
                        "severity": "CRITICAL",
                        "title": (
                            f"{doc_label} منتهٍ منذ {days_ago} يوم — {unit_label} {truck.code}"
                        ),
                        "detail": "يرجى تجديد المستند وتحديث تاريخ الانتهاء في ملف الوحدة",
                        "url_name": "fleet:detail",
                        "url_arg": truck.pk,
                    }
                )
            elif exp_date <= warn_cutoff:
                days_left = (exp_date - today).days
                alerts.append(
                    {
                        "severity": "HIGH",
                        "title": (
                            f"ينتهي {doc_label} خلال {days_left} يومًا — {unit_label} {truck.code}"
                        ),
                        "detail": f"تاريخ الانتهاء: {exp_date}",
                        "url_name": "fleet:detail",
                        "url_arg": truck.pk,
                    }
                )
        t_fuels = [f for f in fuels if f.truck_id == truck.pk]
        t_odos = [o for o in odos if o.truck_id == truck.pk]
        t_exps = [e for e in expenses if e.truck_id == truck.pk]
        t_maints = [m for m in maints if m.truck_id == truck.pk]
        t_revs = [r for r in revenues if r.truck_id == truck.pk]

        readings = (
            [f.odometer_km for f in t_fuels]
            + [o.odometer_km for o in t_odos]
            + [m.odometer_km for m in t_maints]
        )
        if len(readings) >= 2:
            dist = max(readings) - min(readings)
            distance_km: int | None = dist if dist > 0 else None
        else:
            distance_km = None

        liters = sum((f.liters for f in t_fuels), Decimal("0"))
        if distance_km is not None:
            fleet_distance_total += distance_km
        fleet_liters_total += liters

        fuel_amt = sum((f.amount for f in t_fuels), ZERO)
        oc_fuel = fuel_amt + sum(
            (_signed_amount(e) for e in t_exps if e.cost_bucket == CostBucket.OC_FUEL), ZERO
        )
        oc_salaries = sum(
            (_signed_amount(e) for e in t_exps if e.cost_bucket == CostBucket.OC_SALARIES), ZERO
        )
        oc_transport = sum(
            (_signed_amount(e) for e in t_exps if e.cost_bucket == CostBucket.OC_TRANSPORT), ZERO
        )
        licensing = sum(
            (_signed_amount(e) for e in t_exps if e.cost_bucket == CostBucket.LICENSING), ZERO
        )
        maint_cost = sum((m.cost_amount for m in t_maints), ZERO) + sum(
            (_signed_amount(e) for e in t_exps if e.cost_bucket == CostBucket.MAINTENANCE), ZERO
        )
        t_rev = sum((r.amount for r in t_revs), ZERO)

        km_per_liter = _q2(Decimal(distance_km) / liters) if (distance_km and liters > 0) else None
        maint_per_km = _q2(maint_cost / Decimal(distance_km)) if distance_km else None

        fuel_breach = km_per_liter is not None and km_per_liter < thresholds.min_fuel_km_per_liter
        maint_km_breach = (
            maint_per_km is not None and maint_per_km > thresholds.max_maintenance_cost_per_km
        )

        if fuel_breach:
            alerts.append(
                {
                    "severity": "HIGH",
                    "title": (
                        f"شاحنة {truck.code}: السولار {km_per_liter} كم/لتر "
                        f"— أقل من الحد ({thresholds.min_fuel_km_per_liter} كم/لتر)"
                    ),
                    "detail": "راجع التفويلات وقراءات العداد المعتمدة لهذه الفترة",
                    "url_name": "operations:review",
                }
            )
        if maint_km_breach:
            alerts.append(
                {
                    "severity": "HIGH",
                    "title": (
                        f"شاحنة {truck.code}: الصيانة {maint_per_km} ج/كم "
                        f"— تجاوز الحد ({thresholds.max_maintenance_cost_per_km} ج/كم)"
                    ),
                    "detail": "راجع مصروفات الصيانة ومرتجعات المخازن للشاحنة",
                    "url_name": "maintenance:list",
                }
            )

        t_pnl = _compute_pnl_dict(
            revenue=t_rev,
            oc_fuel=oc_fuel,
            oc_salaries=oc_salaries,
            oc_transport=oc_transport,
            licensing=licensing,
            maintenance=maint_cost,
            thresholds=thresholds,
        )

        truck_metrics.append(
            {
                "truck": truck,
                "distance_km": distance_km,
                "liters": _q2(liters),
                "km_per_liter": km_per_liter,
                "maint_per_km": maint_per_km,
                "fuel_breach": fuel_breach,
                "maint_km_breach": maint_km_breach,
                "pnl": t_pnl,
            }
        )

    # Fleet-wide totals (includes fleet-level RevenueEntry where truck is None)
    fleet_rev = sum((r.amount for r in revenues), ZERO)
    fleet_fuel_amt = sum((f.amount for f in fuels), ZERO)
    fleet_oc_fuel = fleet_fuel_amt + sum(
        (_signed_amount(e) for e in expenses if e.cost_bucket == CostBucket.OC_FUEL), ZERO
    )
    fleet_oc_salaries = sum(
        (_signed_amount(e) for e in expenses if e.cost_bucket == CostBucket.OC_SALARIES), ZERO
    )
    fleet_oc_transport = sum(
        (_signed_amount(e) for e in expenses if e.cost_bucket == CostBucket.OC_TRANSPORT), ZERO
    )
    fleet_licensing = sum(
        (_signed_amount(e) for e in expenses if e.cost_bucket == CostBucket.LICENSING), ZERO
    )
    fleet_maintenance = sum((m.cost_amount for m in maints), ZERO) + sum(
        (_signed_amount(e) for e in expenses if e.cost_bucket == CostBucket.MAINTENANCE), ZERO
    )

    fleet_pnl = _compute_pnl_dict(
        revenue=fleet_rev,
        oc_fuel=fleet_oc_fuel,
        oc_salaries=fleet_oc_salaries,
        oc_transport=fleet_oc_transport,
        licensing=fleet_licensing,
        maintenance=fleet_maintenance,
        thresholds=thresholds,
    )

    fleet_km_per_liter = (
        _q2(Decimal(fleet_distance_total) / fleet_liters_total)
        if (fleet_distance_total > 0 and fleet_liters_total > 0)
        else None
    )
    fleet_maint_per_km = (
        _q2(fleet_maintenance / Decimal(fleet_distance_total)) if fleet_distance_total > 0 else None
    )
    fleet_fuel_breach = (
        fleet_km_per_liter is not None and fleet_km_per_liter < thresholds.min_fuel_km_per_liter
    )
    fleet_maint_km_breach = (
        fleet_maint_per_km is not None
        and fleet_maint_per_km > thresholds.max_maintenance_cost_per_km
    )

    # Fleet P&L Action Center alerts
    if fleet_pnl["oc_breach"]:
        alerts.append(
            {
                "severity": "CRITICAL",
                "title": (
                    f"تحذير تشغيل: تكلفة التشغيل {fleet_pnl['oc_pct']}% من الإيراد "
                    f"(الحد {thresholds.max_oc_pct_of_revenue}%)"
                ),
                "detail": "راجع بنود السولار والمرتبات ومصاريف الحركة والإشراف",
                "url_name": "operations:review",
            }
        )
    if fleet_pnl["licensing_breach"]:
        alerts.append(
            {
                "severity": "HIGH",
                "title": (
                    f"تحذير تراخيص: التراخيص {fleet_pnl['licensing_pct']}% من الإيراد "
                    f"(الحد {thresholds.max_licensing_pct_of_revenue}%)"
                ),
                "detail": "تجاوزت مصروفات إدارة التراخيص النسبة المحددة",
                "url_name": "operations:review",
            }
        )
    if fleet_pnl["maintenance_breach"]:
        alerts.append(
            {
                "severity": "CRITICAL",
                "title": (
                    f"تحذير صيانة: الصيانة والمخازن {fleet_pnl['maintenance_pct']}% من الإيراد "
                    f"(الحد {thresholds.max_maintenance_pct_of_revenue}%)"
                ),
                "detail": "تجاوزت تكلفة الصيانة وقطع الغيار النسبة المستهدفة",
                "url_name": "maintenance:list",
            }
        )
    if fleet_pnl["net_profit_breach"]:
        alerts.append(
            {
                "severity": "CRITICAL",
                "title": (
                    f"تحذير ربحية: صافي الربح {fleet_pnl['net_profit_pct']}% من الإيراد "
                    f"(الحد الأدنى {thresholds.min_net_profit_pct}%)"
                ),
                "detail": "صافي الهامش أقل من المستهدف للشركة",
                "url_name": "operations:revenue",
            }
        )

    # 5-Department Breakdown
    dept_totals = {
        Department.LICENSING: sum(
            (_signed_amount(e) for e in expenses if e.department == Department.LICENSING), ZERO
        ),
        Department.WAREHOUSE: sum(
            (_signed_amount(e) for e in expenses if e.department == Department.WAREHOUSE), ZERO
        ),
        Department.MAINTENANCE: sum((m.cost_amount for m in maints), ZERO)
        + sum(
            (_signed_amount(e) for e in expenses if e.department == Department.MAINTENANCE), ZERO
        ),
        Department.OPERATIONS: fleet_fuel_amt
        + sum((_signed_amount(e) for e in expenses if e.department == Department.OPERATIONS), ZERO),
        Department.SUPERVISION: sum(
            (_signed_amount(e) for e in expenses if e.department == Department.SUPERVISION), ZERO
        ),
    }
    total_dept_spend = sum(dept_totals.values(), ZERO)
    departments = [
        {
            "key": key,
            "label": Department(key).label,
            "amount": _q2(amount),
            "share_pct": (
                _q2((amount / total_dept_spend) * HUNDRED) if total_dept_spend > 0 else ZERO
            ),
        }
        for key, amount in dept_totals.items()
    ]

    alerts.sort(key=lambda a: 0 if a["severity"] == "CRITICAL" else 1)

    return {
        "start_date": start_date,
        "end_date": end_date,
        "thresholds": thresholds,
        "fleet_distance_km": fleet_distance_total if fleet_distance_total > 0 else None,
        "fleet_km_per_liter": fleet_km_per_liter,
        "fleet_maint_per_km": fleet_maint_per_km,
        "fleet_fuel_breach": fleet_fuel_breach,
        "fleet_maint_km_breach": fleet_maint_km_breach,
        "pnl": fleet_pnl,
        "departments": departments,
        "total_dept_spend": _q2(total_dept_spend),
        "truck_metrics": truck_metrics,
        "alerts": alerts,
    }


def compute_data_quality(*, company: Company) -> dict[str, Any]:
    """Compute tenant-scoped Data Quality report (missing readings, missing docs, rollbacks)."""
    today = timezone.localdate()
    days_threshold = company.get_int_setting("missing_data_days_threshold", 2)
    cutoff = today - timedelta(days=days_threshold)

    trucks = list(Truck.objects.for_tenant(company).filter(unit_type=Truck.UnitType.TRUCK))
    stale_trucks: list[dict[str, Any]] = []
    for truck in trucks:
        last_odo = (
            OdometerReading.objects.for_tenant(company)
            .filter(truck=truck)
            .exclude(status=AppendOnlyEventModel.Status.REVERSED)
            .order_by("-reading_date")
            .values_list("reading_date", flat=True)
            .first()
        )
        last_fuel = (
            FuelRecord.objects.for_tenant(company)
            .filter(truck=truck)
            .exclude(status=AppendOnlyEventModel.Status.REVERSED)
            .order_by("-fill_date")
            .values_list("fill_date", flat=True)
            .first()
        )
        dates = [d for d in (last_odo, last_fuel) if d is not None]
        if not dates:
            stale_trucks.append({"truck": truck, "days_missing": None, "last_date": None})
        else:
            last_dt = max(dates)
            if last_dt <= cutoff:
                stale_trucks.append(
                    {
                        "truck": truck,
                        "days_missing": (today - last_dt).days,
                        "last_date": last_dt,
                    }
                )

    fuels = list(
        FuelRecord.objects.for_tenant(company)
        .exclude(status=AppendOnlyEventModel.Status.REVERSED)
        .select_related("truck")
    )
    exps = list(
        Expense.objects.for_tenant(company)
        .exclude(status=AppendOnlyEventModel.Status.REVERSED)
        .select_related("truck")
    )
    odos = list(
        OdometerReading.objects.for_tenant(company)
        .exclude(status=AppendOnlyEventModel.Status.REVERSED)
        .select_related("truck")
    )

    missing_docs = [
        {
            "type": "تفويلة وقود",
            "id": f.pk,
            "truck": f.truck,
            "date": f.fill_date,
            "amount": f.amount,
        }
        for f in fuels
        if not f.attachment
    ] + [
        {"type": "مصروف", "id": e.pk, "truck": e.truck, "date": e.expense_date, "amount": e.amount}
        for e in exps
        if not e.attachment
    ]

    rollbacks = [
        {
            "type": "تفويلة وقود",
            "id": f.pk,
            "truck": f.truck,
            "date": f.fill_date,
            "odo": f.odometer_km,
        }
        for f in fuels
        if isinstance(f.original_payload, dict)
        and f.original_payload.get("odometer_rollback_warning")
    ] + [
        {
            "type": "قراءة عداد",
            "id": o.pk,
            "truck": o.truck,
            "date": o.reading_date,
            "odo": o.odometer_km,
        }
        for o in odos
        if isinstance(o.original_payload, dict)
        and o.original_payload.get("odometer_rollback_warning")
    ]

    total_docs_checked = len(fuels) + len(exps)
    completeness_pct = (
        int(round(((total_docs_checked - len(missing_docs)) / total_docs_checked) * 100))
        if total_docs_checked > 0
        else 100
    )

    return {
        "days_threshold": days_threshold,
        "stale_trucks": stale_trucks,
        "missing_docs": missing_docs,
        "rollbacks": rollbacks,
        "completeness_pct": completeness_pct,
        "total_docs_checked": total_docs_checked,
    }
