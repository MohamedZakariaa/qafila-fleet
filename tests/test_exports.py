"""Tenant isolation, RBAC, and safety tests for Excel (.xlsx) exports."""

from datetime import date
from decimal import Decimal
from io import BytesIO

import pytest
from django.test import Client
from django.urls import reverse
from openpyxl import load_workbook

from apps.accounts.models import User
from apps.core.exports import _sanitize_cell
from apps.fleet.services import create_truck
from apps.operations.services import create_fuel_record
from apps.tenants.models import Company


@pytest.mark.django_db
def test_excel_exports_isolate_tenants(
    client: Client,
    company_a: Company,
    company_b: Company,
    owner_a: User,
    owner_b: User,
) -> None:
    truck_a = create_truck(
        company=company_a,
        actor=owner_a,
        code="TR-EXP-A",
        plate_number="أ أ 111",
        model_name="Mercedes",
        current_odometer=1000,
    )
    truck_b = create_truck(
        company=company_b,
        actor=owner_b,
        code="TR-EXP-B",
        plate_number="ب ب 222",
        model_name="Volvo",
        current_odometer=2000,
    )
    create_fuel_record(
        company=company_a,
        actor=owner_a,
        truck=truck_a,
        fill_date=date(2026, 12, 10),
        odometer_km=1200,
        liters=Decimal("100"),
        amount=Decimal("3000"),
    )
    create_fuel_record(
        company=company_b,
        actor=owner_b,
        truck=truck_b,
        fill_date=date(2026, 12, 10),
        odometer_km=2200,
        liters=Decimal("150"),
        amount=Decimal("4500"),
    )

    client.force_login(owner_a)
    for url_name in ("fleet:export", "operations:review_export", "core:management_export"):
        resp = client.get(reverse(url_name))
        assert resp.status_code == 200
        assert (
            resp["Content-Type"]
            == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        wb = load_workbook(BytesIO(resp.content))
        ws = wb.active
        all_values = [str(cell.value) for row in ws.iter_rows() for cell in row if cell.value]
        assert "TR-EXP-A" in all_values
        assert "TR-EXP-B" not in all_values


@pytest.mark.django_db
def test_excel_exports_enforce_rbac(
    client: Client, data_entry_a: User, reviewer_a: User, owner_a: User
) -> None:
    client.force_login(data_entry_a)
    assert client.get(reverse("fleet:export")).status_code == 403
    assert client.get(reverse("maintenance:export")).status_code == 403
    assert client.get(reverse("operations:review_export")).status_code == 403
    assert client.get(reverse("audit:export")).status_code == 403
    assert client.get(reverse("core:management_export")).status_code == 403

    client.force_login(reviewer_a)
    assert client.get(reverse("fleet:export")).status_code == 200
    assert client.get(reverse("maintenance:export")).status_code == 200
    assert client.get(reverse("operations:review_export")).status_code == 200
    assert client.get(reverse("core:management_export")).status_code == 200
    assert client.get(reverse("audit:export")).status_code == 403

    client.force_login(owner_a)
    assert client.get(reverse("audit:export")).status_code == 200


def test_excel_formula_injection_sanitization() -> None:
    assert _sanitize_cell("=SUM(A1:A2)") == "'=SUM(A1:A2)"
    assert _sanitize_cell("+1+1") == "'+1+1"
    assert _sanitize_cell(12345) == 12345
