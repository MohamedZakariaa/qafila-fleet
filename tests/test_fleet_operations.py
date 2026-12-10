"""Tests for Fleet, Operations, Maintenance: Tenant Isolation, RBAC, and Append-Only."""

from datetime import date
from decimal import Decimal
from io import BytesIO

import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import Client
from django.urls import reverse
from openpyxl import Workbook

from apps.accounts.models import User
from apps.audit.models import AuditLog
from apps.core.templatetags.ui_i18n import ar_date, css_pct, fmt_dec, fmt_int
from apps.fleet.models import Driver, Truck
from apps.fleet.services import create_driver, create_truck, import_trucks_from_xlsx
from apps.maintenance.services import log_maintenance_service
from apps.operations.models import FuelRecord
from apps.operations.services import approve_entry, create_fuel_record, reverse_entry
from apps.tenants.context import tenant_context
from apps.tenants.models import Company


@pytest.mark.django_db
def test_fleet_and_operations_tenant_isolation(
    client: Client,
    company_a: Company,
    company_b: Company,
    data_entry_a: User,
    owner_b: User,
) -> None:
    truck_a = create_truck(
        company=company_a,
        actor=data_entry_a,
        code="TR-A1",
        plate_number="أ ب ج 111",
        model_name="Mercedes Actros",
        current_odometer=10000,
    )
    truck_b = create_truck(
        company=company_b,
        actor=owner_b,
        code="TR-B1",
        plate_number="د هـ و 222",
        model_name="Volvo FH",
        current_odometer=20000,
    )

    with tenant_context(company_a):
        codes = list(Truck.objects.values_list("code", flat=True))
        assert codes == ["TR-A1"]

    client.force_login(data_entry_a)
    resp = client.get(reverse("fleet:list"))
    assert resp.status_code == 200
    html = resp.content.decode("utf-8")
    assert "TR-A1" in html
    assert "TR-B1" not in html

    with pytest.raises(ValueError):
        create_fuel_record(
            company=company_a,
            actor=data_entry_a,
            truck=truck_b,
            fill_date=date(2026, 12, 10),
            odometer_km=20500,
            liters=Decimal("200"),
            amount=Decimal("5000"),
        )
    assert truck_a.code == "TR-A1"


@pytest.mark.django_db
def test_data_entry_cannot_review_or_approve(
    client: Client,
    company_a: Company,
    data_entry_a: User,
    owner_a: User,
) -> None:
    truck = create_truck(
        company=company_a,
        actor=data_entry_a,
        code="TR-101",
        plate_number="س ط ن 4821",
        model_name="Mercedes Actros",
        current_odometer=50000,
        next_service_odometer=60000,
    )
    fuel = create_fuel_record(
        company=company_a,
        actor=data_entry_a,
        truck=truck,
        fill_date=date(2026, 12, 10),
        odometer_km=50500,
        liters=Decimal("300"),
        amount=Decimal("9000"),
    )

    client.force_login(data_entry_a)
    assert client.get(reverse("fleet:list")).status_code == 200
    assert client.get(reverse("core:operations_home")).status_code == 200
    assert client.get(reverse("maintenance:list")).status_code == 200
    assert client.get(reverse("operations:review")).status_code == 403

    with pytest.raises(PermissionDenied):
        approve_entry(
            company=company_a,
            actor=data_entry_a,
            entry_type="fuel",
            entry_id=fuel.pk,
        )

    # Owner approves and truck odometer advances
    approved = approve_entry(
        company=company_a,
        actor=owner_a,
        entry_type="fuel",
        entry_id=fuel.pk,
    )
    assert approved.status == "approved"
    truck.refresh_from_db()
    assert truck.current_odometer == 50500


@pytest.mark.django_db
def test_append_only_events_cannot_be_deleted_and_maintenance_updates_due(
    company_a: Company,
    data_entry_a: User,
    owner_a: User,
) -> None:
    truck = create_truck(
        company=company_a,
        actor=data_entry_a,
        code="TR-202",
        plate_number="ق ب ر 9104",
        model_name="Volvo FH 460",
        current_odometer=100000,
        next_service_odometer=100500,
    )
    fuel = create_fuel_record(
        company=company_a,
        actor=data_entry_a,
        truck=truck,
        fill_date=date(2026, 12, 10),
        odometer_km=100200,
        liters=Decimal("250"),
        amount=Decimal("7500"),
    )

    with pytest.raises(ValidationError):
        fuel.delete()

    with pytest.raises(FuelRecord.DoesNotExist):
        with tenant_context(company_a):
            reverse_entry(
                company=company_a,
                actor=owner_a,
                entry_type="fuel",
                entry_id=999999,
                reason="اختبار",
            )

    rec = log_maintenance_service(
        company=company_a,
        actor=data_entry_a,
        truck=truck,
        service_date=date(2026, 12, 10),
        odometer_km=100300,
        service_type="تغيير زيت وفلاتر",
        cost_amount=Decimal("4500"),
    )
    truck.refresh_from_db()
    assert truck.next_service_odometer == 110300
    assert rec.next_due_odometer == 110300


@pytest.mark.django_db
def test_truck_detail_edit_driver_and_tenant_isolation(
    client: Client,
    company_a: Company,
    company_b: Company,
    data_entry_a: User,
    owner_b: User,
) -> None:
    driver1 = create_driver(company=company_a, actor=data_entry_a, name="سائق أول")
    driver2 = create_driver(company=company_a, actor=data_entry_a, name="سائق جديد")
    truck = create_truck(
        company=company_a,
        actor=data_entry_a,
        code="TR-EDIT",
        plate_number="أ ب 505",
        model_name="Actros",
        driver=driver1,
        current_odometer=10000,
    )

    client.force_login(data_entry_a)
    url = reverse("fleet:detail", args=[truck.pk])
    assert client.get(url).status_code == 200

    resp = client.post(
        url,
        {
            "unit_type": Truck.UnitType.TRUCK,
            "plate_number": "أ ب 505",
            "model_name": "Actros 2040",
            "driver": driver2.pk,
            "tank_capacity_liters": 600,
            "usual_km_per_liter": "2.80",
            "next_service_odometer": 20000,
            "status": Truck.Status.ACTIVE,
        },
    )
    assert resp.status_code == 302
    truck.refresh_from_db()
    assert truck.driver_id == driver2.pk
    assert truck.model_name == "Actros 2040"

    with tenant_context(company_a):
        assert AuditLog.objects.filter(action="truck.updated", entity_id=str(truck.pk)).exists()

    # Cross-tenant user cannot view or edit Company A's truck
    client.force_login(owner_b)
    assert client.get(url).status_code == 404
    assert client.post(url, {"plate_number": "HACK"}).status_code == 404


@pytest.mark.django_db
def test_excel_import_trucks_and_drivers(
    company_a: Company,
    company_b: Company,
    data_entry_a: User,
) -> None:
    wb = Workbook()
    ws = wb.active
    ws.append(["الكود", "اللوحة", "الموديل", "السائق", "الخزان", "كم/لتر", "العداد", "الصيانة"])
    ws.append(["TR-901", "أ ب 901", "Actros", "سائق مستورد", 600, 2.85, 50000, 60000])
    ws.append(["TR-901", "مكرر", "Actros", "سائق مستورد", 600, 2.85, 50000, 60000])
    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)

    created, skipped = import_trucks_from_xlsx(company=company_a, actor=data_entry_a, file_obj=buf)
    assert created == 1
    assert skipped == 1
    assert Truck.objects.for_tenant(company_a).filter(code="TR-901").exists()
    assert Driver.objects.for_tenant(company_a).filter(name="سائق مستورد").exists()
    assert not Truck.objects.for_tenant(company_b).filter(code="TR-901").exists()


@pytest.mark.django_db
def test_demo_data_loader_rbac_and_formatting_filters(
    client: Client,
    company_a: Company,
    data_entry_a: User,
    owner_a: User,
) -> None:
    client.force_login(data_entry_a)
    assert client.post(reverse("core:load_demo")).status_code == 403

    client.force_login(owner_a)
    resp = client.post(reverse("core:load_demo"), follow=True)
    assert resp.status_code == 200
    assert Truck.objects.for_tenant(company_a).count() == 4

    assert ar_date(date(2026, 12, 10), "ar") == "10 ديسمبر 2026"
    assert fmt_dec(Decimal("2.5")) == "2.50"
    assert fmt_int(5000) == "5,000"
    assert css_pct(Decimal("12.345")) == "12.35"
