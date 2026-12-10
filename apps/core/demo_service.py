"""One-click realistic demo data seeder for client presentations (tenant-scoped)."""

from datetime import timedelta
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User, UserRole
from apps.audit.services import log_action
from apps.core.permissions import assert_user_role
from apps.fleet.models import Truck
from apps.fleet.services import create_driver, create_truck
from apps.maintenance.services import log_maintenance_service
from apps.operations.models import CostBucket, Department, SubCategory
from apps.operations.services import (
    approve_entry,
    create_expense,
    create_fuel_record,
    create_odometer_reading,
    create_revenue_entry,
)
from apps.tenants.models import Company


@transaction.atomic
def load_demo_data(*, company: Company, actor: User) -> int:
    """Populate realistic sample fleet, operations, and revenue data for `company`."""
    assert_user_role(actor, [UserRole.REVIEWER, UserRole.OWNER], company=company)

    if Truck.objects.for_tenant(company).exists():
        return 0

    today = timezone.localdate()
    start = today.replace(day=1)
    mid = start + timedelta(days=max(0, (today - start).days // 2))

    d1 = create_driver(company=company, actor=actor, name="محمود عبد الله", phone="01012345671")
    d2 = create_driver(company=company, actor=actor, name="أحمد السيد", phone="01012345672")
    d3 = create_driver(company=company, actor=actor, name="كريم حسن", phone="01012345673")
    d4 = create_driver(company=company, actor=actor, name="حسام علي", phone="01012345674")

    t1 = create_truck(
        company=company,
        actor=actor,
        code="TR-101",
        plate_number="س ط ن 4821",
        model_name="Mercedes Actros 2040",
        driver=d1,
        usual_km_per_liter=Decimal("2.85"),
        current_odometer=248000,
        next_service_odometer=251300,
    )
    t2 = create_truck(
        company=company,
        actor=actor,
        code="TR-102",
        plate_number="ق ب ر 9104",
        model_name="Volvo FH 460",
        driver=d2,
        usual_km_per_liter=Decimal("2.90"),
        current_odometer=312000,
        next_service_odometer=320600,
    )
    t3 = create_truck(
        company=company,
        actor=actor,
        code="TR-103",
        plate_number="د هـ و 3319",
        model_name="MAN TGX 18.440",
        driver=d3,
        usual_km_per_liter=Decimal("2.75"),
        current_odometer=194200,
        next_service_odometer=195000,
    )
    t4 = create_truck(
        company=company,
        actor=actor,
        code="TR-104",
        plate_number="أ ن م 7720",
        model_name="Mercedes Actros 1844",
        driver=d4,
        usual_km_per_liter=Decimal("2.80"),
        current_odometer=276100,
        next_service_odometer=275700,
    )

    # Approved fuel & odometer readings (TR-101 breaches 2.50 km/L -> 2.00 km/L)
    f1 = create_fuel_record(
        company=company,
        actor=actor,
        truck=t1,
        fill_date=start,
        odometer_km=248000,
        liters=Decimal("500"),
        amount=Decimal("10000"),
    )
    approve_entry(company=company, actor=actor, entry_type="fuel", entry_id=f1.pk)
    o1 = create_odometer_reading(
        company=company, actor=actor, truck=t1, reading_date=today, odometer_km=249000
    )
    approve_entry(company=company, actor=actor, entry_type="odo", entry_id=o1.pk)

    f2 = create_fuel_record(
        company=company,
        actor=actor,
        truck=t2,
        fill_date=start,
        odometer_km=312000,
        liters=Decimal("400"),
        amount=Decimal("8000"),
    )
    approve_entry(company=company, actor=actor, entry_type="fuel", entry_id=f2.pk)
    o2 = create_odometer_reading(
        company=company, actor=actor, truck=t2, reading_date=today, odometer_km=313200
    )
    approve_entry(company=company, actor=actor, entry_type="odo", entry_id=o2.pk)

    f4 = create_fuel_record(
        company=company,
        actor=actor,
        truck=t4,
        fill_date=start,
        odometer_km=276100,
        liters=Decimal("350"),
        amount=Decimal("7000"),
    )
    approve_entry(company=company, actor=actor, entry_type="fuel", entry_id=f4.pk)
    o4 = create_odometer_reading(
        company=company, actor=actor, truck=t4, reading_date=today, odometer_km=277100
    )
    approve_entry(company=company, actor=actor, entry_type="odo", entry_id=o4.pk)

    # 5-Department Expenses + Warehouse Return
    demo_expenses = [
        (
            t2,
            Department.OPERATIONS,
            SubCategory.OPS_ROUTES,
            CostBucket.OC_SALARIES,
            "12000",
            "expense",
        ),
        (
            t1,
            Department.SUPERVISION,
            SubCategory.SUP_PREP,
            CostBucket.OC_TRANSPORT,
            "4500",
            "expense",
        ),
        (
            t3,
            Department.LICENSING,
            SubCategory.LIC_RENEWAL,
            CostBucket.LICENSING,
            "3800",
            "expense",
        ),
        (
            t4,
            Department.MAINTENANCE,
            SubCategory.MAINT_TIRES,
            CostBucket.MAINTENANCE,
            "9500",
            "expense",
        ),
        (
            t4,
            Department.WAREHOUSE,
            SubCategory.WAREHOUSE_ISSUE,
            CostBucket.MAINTENANCE,
            "4000",
            "expense",
        ),
        (
            t4,
            Department.WAREHOUSE,
            SubCategory.WAREHOUSE_RETURN,
            CostBucket.MAINTENANCE,
            "1500",
            "return",
        ),
    ]
    for trk, dept, sub, bkt, amt, drc in demo_expenses:
        exp = create_expense(
            company=company,
            actor=actor,
            truck=trk,
            expense_date=mid,
            department=dept,
            sub_category=sub,
            cost_bucket=bkt,
            entry_direction=drc,
            amount=Decimal(amt),
        )
        approve_entry(company=company, actor=actor, entry_type="exp", entry_id=exp.pk)

    # One pending draft for Review queue
    create_expense(
        company=company,
        actor=actor,
        truck=t3,
        expense_date=today,
        department=Department.SUPERVISION,
        sub_category=SubCategory.SUP_RESCUE,
        amount=Decimal("1800"),
        note="إنقاذ طريق السويس (بانتظار المراجعة)",
    )

    # Maintenance record on TR-102
    log_maintenance_service(
        company=company,
        actor=actor,
        truck=t2,
        service_date=mid,
        odometer_km=313200,
        service_type="تغيير زيت",
        cost_amount=Decimal("3200"),
        next_due_odometer=323200,
    )

    # Approved Revenue
    rev = create_revenue_entry(
        company=company,
        actor=actor,
        entry_date=mid,
        amount=Decimal("110000"),
        note="إيرادات تشغيل الشهر الحالي",
    )
    approve_entry(company=company, actor=actor, entry_type="rev", entry_id=rev.pk)

    log_action(
        company=company,
        actor=actor,
        action="demo.loaded",
        entity_type="Company",
        entity_id=str(company.pk),
        reason="تشغيل بيانات العرض التجريبي",
    )
    return 4
