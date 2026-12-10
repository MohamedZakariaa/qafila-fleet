"""Tests for Slices 5, 6, and 7: Alerts, Plans, Data Quality, Reversals, Backup & Security."""

from datetime import timedelta
from decimal import Decimal
from pathlib import Path

import pytest
from django.core.cache import cache
from django.core.management import call_command
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.alerts.models import Alert
from apps.alerts.rules import (
    check_fuel_over_tank,
    check_fuel_variance,
    check_large_expense_no_doc,
    check_stale_odometer,
)
from apps.alerts.services import run_alerts_for_company, tag_alert_feedback
from apps.core.kpi_service import compute_data_quality
from apps.fleet.services import create_truck
from apps.maintenance.models import MaintenanceRecord
from apps.maintenance.services import create_maintenance_plan, log_maintenance_service
from apps.operations.models import Department, FuelRecord
from apps.operations.services import (
    approve_entry,
    create_expense,
    create_fuel_record,
    create_odometer_reading,
    reverse_entry,
)
from apps.tenants.models import Company


@pytest.mark.django_db
def test_four_alert_rules_and_cron_command(
    company_a: Company,
    company_b: Company,
    owner_a: User,
) -> None:
    today = timezone.localdate()
    truck = create_truck(
        company=company_a,
        actor=owner_a,
        code="TR-ALR",
        plate_number="أ 500",
        model_name="Actros",
        tank_capacity_liters=600,
        usual_km_per_liter=Decimal("3.00"),
        current_odometer=10000,
    )

    # Rule 1: Over tank (650 > 600)
    create_fuel_record(
        company=company_a,
        actor=owner_a,
        truck=truck,
        fill_date=today - timedelta(days=5),
        odometer_km=10000,
        liters=Decimal("650.00"),
        amount=Decimal("13000.00"),
    )
    assert len(check_fuel_over_tank(company_a)) == 1

    # Rule 2: Fuel variance (500 km / 500 L = 1.00 km/L vs 3.00 usual)
    f1 = create_fuel_record(
        company=company_a,
        actor=owner_a,
        truck=truck,
        fill_date=today - timedelta(days=4),
        odometer_km=10000,
        liters=Decimal("500.00"),
        amount=Decimal("10000.00"),
    )
    approve_entry(company=company_a, actor=owner_a, entry_type="fuel", entry_id=f1.pk)
    o1 = create_odometer_reading(
        company=company_a,
        actor=owner_a,
        truck=truck,
        reading_date=today - timedelta(days=3),
        odometer_km=10500,
    )
    approve_entry(company=company_a, actor=owner_a, entry_type="odo", entry_id=o1.pk)
    assert len(check_fuel_variance(company_a)) == 1

    # Rule 3: Large expense without document (>= 5000)
    create_expense(
        company=company_a,
        actor=owner_a,
        truck=truck,
        expense_date=today,
        department=Department.MAINTENANCE,
        amount=Decimal("7500.00"),
    )
    assert len(check_large_expense_no_doc(company_a)) == 1

    # Rule 4: Stale odometer (last reading 3 days ago >= threshold 2)
    assert len(check_stale_odometer(company_a)) == 1

    # Run cron command & verify deduplication + tenant isolation
    call_command("run_alert_rules")
    assert Alert.objects.for_tenant(company_a).count() == 4
    assert Alert.objects.for_tenant(company_b).count() == 0
    assert run_alerts_for_company(company_a) == 0


@pytest.mark.django_db
def test_action_center_rbac_and_feedback_tagging(
    client: Client,
    company_a: Company,
    data_entry_a: User,
    reviewer_a: User,
) -> None:
    truck = create_truck(
        company=company_a,
        actor=reviewer_a,
        code="TR-AC",
        plate_number="أ 600",
        model_name="Volvo",
        current_odometer=1000,
    )
    create_expense(
        company=company_a,
        actor=data_entry_a,
        truck=truck,
        expense_date=timezone.localdate(),
        department=Department.MAINTENANCE,
        amount=Decimal("6000.00"),
    )
    run_alerts_for_company(company_a)
    alert = Alert.objects.for_tenant(company_a).first()
    assert alert is not None

    client.force_login(data_entry_a)
    assert client.get(reverse("alerts:center")).status_code == 403

    client.force_login(reviewer_a)
    assert client.get(reverse("alerts:center")).status_code == 200
    tag_alert_feedback(
        company=company_a,
        actor=reviewer_a,
        alert=alert,
        feedback=Alert.Feedback.TRUE_POSITIVE,
        note="تم التأكد من الفاتورة",
    )
    alert.refresh_from_db()
    assert alert.status == Alert.Status.RESOLVED
    assert alert.feedback == Alert.Feedback.TRUE_POSITIVE


@pytest.mark.django_db
def test_maintenance_plan_retroactive_odometer_data_quality_and_linked_reversal(
    client: Client,
    company_a: Company,
    owner_a: User,
    data_entry_a: User,
) -> None:
    today = timezone.localdate()
    truck = create_truck(
        company=company_a,
        actor=owner_a,
        code="TR-MP",
        plate_number="أ 700",
        model_name="MAN",
        current_odometer=20000,
    )
    plan = create_maintenance_plan(
        company=company_a,
        actor=owner_a,
        truck=truck,
        service_type=MaintenanceRecord.ServiceType.OIL_CHANGE,
        interval_km=10000,
        last_service_odometer=9500,  # next due = 19500 < 20000 -> overdue
    )
    assert plan.plan_status() == "overdue"

    log_maintenance_service(
        company=company_a,
        actor=owner_a,
        truck=truck,
        service_date=today,
        odometer_km=20000,
        service_type=MaintenanceRecord.ServiceType.OIL_CHANGE,
        cost_amount=Decimal("2500"),
    )
    plan.refresh_from_db()
    assert plan.last_service_odometer == 20000
    assert plan.plan_status() == "ok"

    # Retroactive odometer reading allowed as draft with warning
    retro = create_odometer_reading(
        company=company_a,
        actor=data_entry_a,
        truck=truck,
        reading_date=today - timedelta(days=5),
        odometer_km=19000,
    )
    assert retro.original_payload["odometer_rollback_warning"] is True

    # Linked reversal on approved fuel record
    f = create_fuel_record(
        company=company_a,
        actor=data_entry_a,
        truck=truck,
        fill_date=today,
        odometer_km=20100,
        liters=Decimal("100"),
        amount=Decimal("2000"),
    )
    approve_entry(company=company_a, actor=owner_a, entry_type="fuel", entry_id=f.pk)
    reverse_entry(
        company=company_a,
        actor=owner_a,
        entry_type="fuel",
        entry_id=f.pk,
        reason="تصحيح خطأ إدخال",
    )
    assert FuelRecord.objects.for_tenant(company_a).filter(reversed_of=f).exists()

    # Data quality & daily report views
    dq = compute_data_quality(company=company_a)
    assert len(dq["rollbacks"]) == 1
    client.force_login(data_entry_a)
    assert client.get(reverse("core:data_quality")).status_code == 403
    assert client.get(reverse("core:daily_report")).status_code == 403
    client.force_login(owner_a)
    assert client.get(reverse("core:data_quality")).status_code == 200
    assert client.get(reverse("core:daily_report")).status_code == 200


def test_backup_and_restore_sqlite_roundtrip(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    settings: object,
) -> None:
    from django.db import connections

    db_file = tmp_path / "test_backup.sqlite3"
    db_file.write_bytes(b"ORIGINAL_DB_BYTES")
    monkeypatch.setitem(settings.DATABASES["default"], "ENGINE", "django.db.backends.sqlite3")
    monkeypatch.setitem(settings.DATABASES["default"], "NAME", str(db_file))
    monkeypatch.setattr(connections, "close_all", lambda: None)

    backup_file = tmp_path / "bak.sqlite3"
    call_command("backup_db", output=str(backup_file))
    db_file.write_bytes(b"CORRUPTED_BYTES")
    call_command("restore_db", str(backup_file))
    assert db_file.read_bytes() == b"ORIGINAL_DB_BYTES"


@pytest.mark.django_db
def test_login_brute_force_lockout(
    client: Client,
    owner_a: User,
) -> None:
    cache.clear()
    login_url = reverse("accounts:login")
    for _ in range(5):
        client.post(login_url, {"username": owner_a.username, "password": "wrong"})
    locked_resp = client.post(login_url, {"username": owner_a.username, "password": "wrong"})
    assert "15 دقيقة" in locked_resp.content.decode("utf-8")
