"""Tests for 5-Department Cost Control, KPI Math, P&L Waterfall, RBAC, and Tenant Isolation."""

from datetime import date
from decimal import Decimal

import pytest
from django.core.exceptions import PermissionDenied
from django.test import Client
from django.urls import reverse

from apps.accounts.models import User
from apps.core.kpi_service import compute_fleet_kpis
from apps.fleet.services import create_truck
from apps.operations.models import CostBucket, Department, EntryDirection, SubCategory
from apps.operations.services import (
    approve_entry,
    create_expense,
    create_fuel_record,
    create_odometer_reading,
    create_revenue_entry,
)
from apps.tenants.models import Company
from apps.tenants.services import update_company_settings


@pytest.mark.django_db
def test_pnl_waterfall_exact_ratios_and_warehouse_return_netting(
    company_a: Company,
    owner_a: User,
) -> None:
    truck = create_truck(
        company=company_a,
        actor=owner_a,
        code="TR-KPI-1",
        plate_number="أ ب ج 100",
        model_name="Actros",
        current_odometer=10000,
    )
    # Revenue = 100,000
    rev = create_revenue_entry(
        company=company_a,
        actor=owner_a,
        truck=truck,
        entry_date=date(2026, 12, 5),
        amount=Decimal("100000.00"),
    )
    approve_entry(company=company_a, actor=owner_a, entry_type="rev", entry_id=rev.pk)

    # OC = 50,000 (50.00%): fuel 30,000 + salaries 15,000 + transport 5,000
    f1 = create_fuel_record(
        company=company_a,
        actor=owner_a,
        truck=truck,
        fill_date=date(2026, 12, 2),
        odometer_km=10000,
        liters=Decimal("500.00"),
        amount=Decimal("15000.00"),
    )
    approve_entry(company=company_a, actor=owner_a, entry_type="fuel", entry_id=f1.pk)

    f2 = create_fuel_record(
        company=company_a,
        actor=owner_a,
        truck=truck,
        fill_date=date(2026, 12, 8),
        odometer_km=12500,  # distance = 2500 km / 1000 L = 2.50 km/L (exact boundary)
        liters=Decimal("500.00"),
        amount=Decimal("15000.00"),
    )
    approve_entry(company=company_a, actor=owner_a, entry_type="fuel", entry_id=f2.pk)

    e_sal = create_expense(
        company=company_a,
        actor=owner_a,
        truck=truck,
        expense_date=date(2026, 12, 4),
        department=Department.OPERATIONS,
        cost_bucket=CostBucket.OC_SALARIES,
        amount=Decimal("15000.00"),
    )
    approve_entry(company=company_a, actor=owner_a, entry_type="exp", entry_id=e_sal.pk)

    e_tr = create_expense(
        company=company_a,
        actor=owner_a,
        truck=truck,
        expense_date=date(2026, 12, 4),
        department=Department.SUPERVISION,
        cost_bucket=CostBucket.OC_TRANSPORT,
        amount=Decimal("5000.00"),
    )
    approve_entry(company=company_a, actor=owner_a, entry_type="exp", entry_id=e_tr.pk)

    # Licensing = 5,000 (5.00%)
    e_lic = create_expense(
        company=company_a,
        actor=owner_a,
        truck=truck,
        expense_date=date(2026, 12, 5),
        department=Department.LICENSING,
        amount=Decimal("5000.00"),
    )
    approve_entry(company=company_a, actor=owner_a, entry_type="exp", entry_id=e_lic.pk)

    # Maintenance = 15,000 + Warehouse 15,000 - Warehouse Return 5,000 = 25,000 (25.00%)
    # Note: 25,000 / 2500 km = 10.00 EGP/km -> triggers > 6.00 EGP/km alert!
    e_m = create_expense(
        company=company_a,
        actor=owner_a,
        truck=truck,
        expense_date=date(2026, 12, 6),
        department=Department.MAINTENANCE,
        amount=Decimal("15000.00"),
    )
    approve_entry(company=company_a, actor=owner_a, entry_type="exp", entry_id=e_m.pk)

    e_w = create_expense(
        company=company_a,
        actor=owner_a,
        truck=truck,
        expense_date=date(2026, 12, 6),
        department=Department.WAREHOUSE,
        entry_direction=EntryDirection.EXPENSE,
        amount=Decimal("15000.00"),
    )
    approve_entry(company=company_a, actor=owner_a, entry_type="exp", entry_id=e_w.pk)

    e_wr = create_expense(
        company=company_a,
        actor=owner_a,
        truck=truck,
        expense_date=date(2026, 12, 7),
        department=Department.WAREHOUSE,
        entry_direction=EntryDirection.RETURN,
        amount=Decimal("5000.00"),
    )
    approve_entry(company=company_a, actor=owner_a, entry_type="exp", entry_id=e_wr.pk)

    kpi = compute_fleet_kpis(
        company=company_a,
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 31),
    )
    pnl = kpi["pnl"]
    assert pnl["revenue"] == Decimal("100000.00")
    assert pnl["oc"] == Decimal("50000.00")
    assert pnl["oc_pct"] == Decimal("50.00")
    assert pnl["oc_breach"] is False
    assert pnl["gross_profit"] == Decimal("50000.00")
    assert pnl["licensing"] == Decimal("5000.00")
    assert pnl["licensing_pct"] == Decimal("5.00")
    assert pnl["licensing_breach"] is False
    assert pnl["maintenance"] == Decimal("25000.00")
    assert pnl["maintenance_pct"] == Decimal("25.00")
    assert pnl["maintenance_breach"] is False
    assert pnl["net_profit"] == Decimal("20000.00")
    assert pnl["net_profit_pct"] == Decimal("20.00")
    assert pnl["net_profit_breach"] is False

    # Operational efficiency: 2.50 km/L (not breached), 10.00 EGP/km (> 6.00 breached!)
    assert kpi["fleet_km_per_liter"] == Decimal("2.50")
    assert kpi["fleet_fuel_breach"] is False
    assert kpi["fleet_maint_per_km"] == Decimal("10.00")
    assert kpi["fleet_maint_km_breach"] is True
    assert any("الصيانة 10.00 ج/كم" in a["title"] for a in kpi["alerts"])

    # Warehouse department net = 15,000 - 5,000 = 10,000
    dept_map = {d["key"]: d["amount"] for d in kpi["departments"]}
    assert dept_map[Department.WAREHOUSE] == Decimal("10000.00")


@pytest.mark.django_db
def test_fuel_km_per_liter_breach_and_zero_edge_cases(
    company_a: Company,
    owner_a: User,
) -> None:
    truck = create_truck(
        company=company_a,
        actor=owner_a,
        code="TR-EDGE",
        plate_number="س ص ع 999",
        model_name="Volvo",
        current_odometer=1000,
    )
    # Zero revenue & zero distance -> safe None ratios, no alerts
    empty_kpi = compute_fleet_kpis(
        company=company_a,
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 31),
    )
    assert empty_kpi["pnl"]["has_revenue"] is False
    assert empty_kpi["pnl"]["oc_pct"] is None
    assert empty_kpi["fleet_km_per_liter"] is None
    assert empty_kpi["fleet_maint_per_km"] is None
    assert empty_kpi["alerts"] == []

    # 1000 km distance on 500 L -> 2.00 km/L (< 2.50 breach!)
    f = create_fuel_record(
        company=company_a,
        actor=owner_a,
        truck=truck,
        fill_date=date(2026, 12, 1),
        odometer_km=1000,
        liters=Decimal("500.00"),
        amount=Decimal("10000.00"),
    )
    approve_entry(company=company_a, actor=owner_a, entry_type="fuel", entry_id=f.pk)
    o = create_odometer_reading(
        company=company_a,
        actor=owner_a,
        truck=truck,
        reading_date=date(2026, 12, 5),
        odometer_km=2000,
    )
    approve_entry(company=company_a, actor=owner_a, entry_type="odo", entry_id=o.pk)

    breach_kpi = compute_fleet_kpis(
        company=company_a,
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 31),
    )
    assert breach_kpi["fleet_km_per_liter"] == Decimal("2.00")
    assert breach_kpi["fleet_fuel_breach"] is True
    assert any("السولار 2.00 كم/لتر" in a["title"] for a in breach_kpi["alerts"])


@pytest.mark.django_db
def test_rbac_blocks_data_entry_from_revenue_and_management_pnl(
    client: Client,
    company_a: Company,
    data_entry_a: User,
) -> None:
    client.force_login(data_entry_a)
    assert client.get(reverse("core:management_home")).status_code == 403
    assert client.get(reverse("operations:revenue")).status_code == 403
    assert client.get(reverse("core:management_export")).status_code == 403

    with pytest.raises(PermissionDenied):
        create_revenue_entry(
            company=company_a,
            actor=data_entry_a,
            entry_date=date(2026, 12, 10),
            amount=Decimal("5000.00"),
        )


@pytest.mark.django_db
def test_kpi_thresholds_and_data_isolated_between_tenants(
    company_a: Company,
    company_b: Company,
    owner_a: User,
    owner_b: User,
) -> None:
    update_company_settings(
        company=company_a,
        actor=owner_a,
        settings_patch={"min_fuel_km_per_liter": "3.00"},
    )
    rev_b = create_revenue_entry(
        company=company_b,
        actor=owner_b,
        entry_date=date(2026, 12, 5),
        amount=Decimal("90000.00"),
    )
    approve_entry(company=company_b, actor=owner_b, entry_type="rev", entry_id=rev_b.pk)

    kpi_a = compute_fleet_kpis(
        company=company_a,
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 31),
    )
    kpi_b = compute_fleet_kpis(
        company=company_b,
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 31),
    )
    assert kpi_a["thresholds"].min_fuel_km_per_liter == Decimal("3.00")
    assert kpi_b["thresholds"].min_fuel_km_per_liter == Decimal("2.50")
    assert kpi_a["pnl"]["revenue"] == Decimal("0.00")
    assert kpi_b["pnl"]["revenue"] == Decimal("90000.00")


@pytest.mark.django_db
def test_department_sub_categories_auto_map_buckets(
    company_a: Company,
    owner_a: User,
) -> None:
    truck = create_truck(
        company=company_a,
        actor=owner_a,
        code="TR-SUB",
        plate_number="أ أ 777",
        model_name="MAN",
        current_odometer=1000,
    )
    w_ret = create_expense(
        company=company_a,
        actor=owner_a,
        truck=truck,
        expense_date=date(2026, 12, 10),
        department=Department.WAREHOUSE,
        sub_category=SubCategory.WAREHOUSE_RETURN,
        amount=Decimal("400.00"),
    )
    assert w_ret.cost_bucket == CostBucket.MAINTENANCE
    assert w_ret.entry_direction == EntryDirection.RETURN

    w_ops = create_expense(
        company=company_a,
        actor=owner_a,
        truck=truck,
        expense_date=date(2026, 12, 10),
        department=Department.WAREHOUSE,
        sub_category=SubCategory.WAREHOUSE_OPS,
        amount=Decimal("600.00"),
    )
    assert w_ops.cost_bucket == CostBucket.OC_TRANSPORT
    assert w_ops.entry_direction == EntryDirection.EXPENSE
