"""Tests for Truck/Trailer unit_type, License/Insurance Expiry Alerts, and Vendor Tagging."""

from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.core.kpi_service import compute_fleet_kpis
from apps.fleet.models import Truck
from apps.fleet.services import create_truck
from apps.operations.models import Department
from apps.operations.services import create_expense, create_fuel_record
from apps.tenants.models import Company


@pytest.mark.django_db
def test_create_truck_and_trailer_with_null_fuel_odometer(
    client: Client,
    company_a: Company,
    data_entry_a: User,
) -> None:
    truck = create_truck(
        company=company_a,
        actor=data_entry_a,
        unit_type=Truck.UnitType.TRUCK,
        code="TR-701",
        plate_number="أ ب 701",
        model_name="Mercedes Actros",
        current_odometer=120000,
    )
    trailer = create_truck(
        company=company_a,
        actor=data_entry_a,
        unit_type=Truck.UnitType.TRAILER,
        code="TL-08",
        plate_number="م ق 808",
        model_name="Schmitz Flatbed",
        tank_capacity_liters=None,
        usual_km_per_liter=None,
        current_odometer=None,
        next_service_odometer=None,
    )
    assert truck.is_trailer is False
    assert trailer.is_trailer is True
    assert trailer.tank_capacity_liters is None
    assert trailer.current_odometer is None
    assert trailer.remaining_service_km is None

    client.force_login(data_entry_a)
    resp = client.get(f"{reverse('fleet:list')}?unit_type=trailer")
    html = resp.content.decode("utf-8")
    assert "TL-08" in html
    assert "TR-701" not in html


@pytest.mark.django_db
def test_document_expiry_alerts_critical_high_and_safe_nulls(
    company_a: Company,
    owner_a: User,
) -> None:
    today = timezone.localdate()

    # Expired license -> CRITICAL
    create_truck(
        company=company_a,
        actor=owner_a,
        code="TR-EXP",
        plate_number="أ 1",
        model_name="Actros",
        license_expiry_date=today - timedelta(days=5),
        insurance_expiry_date=today + timedelta(days=90),  # > 30 days -> no alert
    )
    # Expiring within 30 days -> HIGH
    create_truck(
        company=company_a,
        actor=owner_a,
        unit_type=Truck.UnitType.TRAILER,
        code="TL-WARN",
        plate_number="م 2",
        model_name="Flatbed",
        insurance_expiry_date=today + timedelta(days=12),
        insurance_company="مصر للتأمين",
    )
    # Null dates -> no crash, no alert
    create_truck(
        company=company_a,
        actor=owner_a,
        code="TR-NULL",
        plate_number="أ 3",
        model_name="Volvo",
    )

    kpi = compute_fleet_kpis(
        company=company_a,
        start_date=date(today.year, today.month, 1),
        end_date=today,
    )
    alerts = kpi["alerts"]
    assert any(a["severity"] == "CRITICAL" and "TR-EXP" in a["title"] for a in alerts)
    assert any(a["severity"] == "HIGH" and "TL-WARN" in a["title"] for a in alerts)
    assert not any("TR-NULL" in a["title"] for a in alerts)


@pytest.mark.django_db
def test_vendor_name_autocomplete_and_alerts_isolated_across_tenants(
    client: Client,
    company_a: Company,
    company_b: Company,
    owner_a: User,
    owner_b: User,
) -> None:
    today = timezone.localdate()
    t_a = create_truck(
        company=company_a,
        actor=owner_a,
        code="TR-VA",
        plate_number="أ 10",
        model_name="Actros",
        current_odometer=1000,
    )
    t_b = create_truck(
        company=company_b,
        actor=owner_b,
        code="TR-VB",
        plate_number="ب 20",
        model_name="Volvo",
        current_odometer=2000,
        license_expiry_date=today - timedelta(days=2),
    )

    create_fuel_record(
        company=company_a,
        actor=owner_a,
        truck=t_a,
        fill_date=today,
        odometer_km=1100,
        liters=Decimal("100"),
        amount=Decimal("2000"),
        vendor_name="محطة التعاون السويس",
    )
    create_expense(
        company=company_b,
        actor=owner_b,
        truck=t_b,
        expense_date=today,
        department=Department.MAINTENANCE,
        amount=Decimal("3000"),
        vendor_name="ورشة سرية للشركة الثانية",
    )

    client.force_login(owner_a)
    ops_html = client.get(reverse("core:operations_home")).content.decode("utf-8")
    assert "محطة التعاون السويس" in ops_html
    assert "ورشة سرية للشركة الثانية" not in ops_html

    rev_html = client.get(f"{reverse('operations:review')}?q=التعاون").content.decode("utf-8")
    assert "محطة التعاون السويس" in rev_html
    assert "ورشة سرية للشركة الثانية" not in rev_html

    kpi_a = compute_fleet_kpis(
        company=company_a,
        start_date=date(today.year, today.month, 1),
        end_date=today,
    )
    assert not any("TR-VB" in a["title"] for a in kpi_a["alerts"])
