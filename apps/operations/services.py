"""Service layer for creating, approving, and reversing operational & revenue events."""

from datetime import date
from decimal import Decimal
from typing import Any

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User, UserRole
from apps.audit.services import log_action
from apps.core.models import AppendOnlyEventModel
from apps.core.permissions import assert_user_role
from apps.fleet.models import Truck
from apps.operations.models import (
    CostBucket,
    Department,
    EntryDirection,
    Expense,
    FuelRecord,
    OdometerReading,
    RevenueEntry,
    SubCategory,
)
from apps.tenants.models import Company

ENTRY_MODEL_MAP: dict[str, type[AppendOnlyEventModel]] = {
    "fuel": FuelRecord,
    "odo": OdometerReading,
    "exp": Expense,
    "rev": RevenueEntry,
}


def resolve_cost_bucket(
    department: str,
    cost_bucket: str | None = None,
    entry_direction: str = EntryDirection.EXPENSE,
    sub_category: str | None = None,
) -> tuple[str, str]:
    """
    Auto-map a 5-department choice & sub-category to its canonical CostBucket and EntryDirection.
    """
    if department == Department.LICENSING:
        return CostBucket.LICENSING, EntryDirection.EXPENSE
    if department == Department.MAINTENANCE:
        return CostBucket.MAINTENANCE, EntryDirection.EXPENSE
    if department == Department.WAREHOUSE:
        if sub_category == SubCategory.WAREHOUSE_RETURN:
            return CostBucket.MAINTENANCE, EntryDirection.RETURN
        if sub_category == SubCategory.WAREHOUSE_OPS:
            return CostBucket.OC_TRANSPORT, EntryDirection.EXPENSE
        direction = (
            EntryDirection.RETURN
            if entry_direction == EntryDirection.RETURN
            else EntryDirection.EXPENSE
        )
        return CostBucket.MAINTENANCE, direction

    # operations / supervision -> OC buckets
    allowed_oc = {CostBucket.OC_FUEL, CostBucket.OC_SALARIES, CostBucket.OC_TRANSPORT}
    resolved = cost_bucket if cost_bucket in allowed_oc else CostBucket.OC_TRANSPORT
    return resolved, EntryDirection.EXPENSE


def _validate_truck_tenant(truck: Truck, company: Company) -> None:
    if truck.company_id != company.pk:
        raise ValueError("الشاحنة المحددة لا تنتمي لنفس الشركة.")


@transaction.atomic
def create_fuel_record(
    *,
    company: Company,
    actor: User,
    truck: Truck,
    fill_date: date,
    odometer_km: int,
    liters: Decimal,
    amount: Decimal,
    fill_type: str = FuelRecord.FillType.FULL,
    vendor_name: str = "",
    note: str = "",
    attachment: Any = None,
) -> FuelRecord:
    """Create a draft FuelRecord with odometer and tank-capacity validation."""
    assert_user_role(
        actor,
        [UserRole.DATA_ENTRY, UserRole.REVIEWER, UserRole.OWNER],
        company=company,
    )
    _validate_truck_tenant(truck, company)

    cur_odo = truck.current_odometer or 0
    tank_cap = truck.tank_capacity_liters or 600
    if liters <= 0:
        raise ValidationError("كمية الوقود يجب أن تكون أكبر من صفر.")
    if amount <= 0:
        raise ValidationError("قيمة التفويلة يجب أن تكون أكبر من صفر.")

    rollback_warning = odometer_km < cur_odo
    over_tank_warning = liters > tank_cap

    payload = {
        "truck_id": truck.pk,
        "fill_date": str(fill_date),
        "odometer_km": odometer_km,
        "liters": str(liters),
        "amount": str(amount),
        "fill_type": fill_type,
        "vendor_name": vendor_name,
        "note": note,
        "odometer_rollback_warning": rollback_warning,
        "over_tank_warning": over_tank_warning,
    }
    record = FuelRecord.unscoped_objects.create(
        company=company,
        truck=truck,
        fill_date=fill_date,
        odometer_km=odometer_km,
        liters=liters,
        amount=amount,
        fill_type=fill_type,
        vendor_name=vendor_name.strip(),
        note=note.strip(),
        attachment=attachment,
        status=AppendOnlyEventModel.Status.DRAFT,
        source=AppendOnlyEventModel.Source.MANUAL,
        original_payload=payload,
        created_by=actor,
    )
    log_action(
        company=company,
        actor=actor,
        action="fuel_record.created",
        entity_type="FuelRecord",
        entity_id=str(record.pk),
        new_values=payload,
        reason="تسجيل تفويلة وقود (مسودة)",
    )
    return record


@transaction.atomic
def create_odometer_reading(
    *,
    company: Company,
    actor: User,
    truck: Truck,
    reading_date: date,
    odometer_km: int,
    note: str = "",
    attachment: Any = None,
) -> OdometerReading:
    """Create a draft OdometerReading with non-rollback validation."""
    assert_user_role(
        actor,
        [UserRole.DATA_ENTRY, UserRole.REVIEWER, UserRole.OWNER],
        company=company,
    )
    _validate_truck_tenant(truck, company)

    cur_odo = truck.current_odometer or 0
    rollback_warning = odometer_km < cur_odo

    payload = {
        "truck_id": truck.pk,
        "reading_date": str(reading_date),
        "odometer_km": odometer_km,
        "note": note,
        "odometer_rollback_warning": rollback_warning,
    }
    reading = OdometerReading.unscoped_objects.create(
        company=company,
        truck=truck,
        reading_date=reading_date,
        odometer_km=odometer_km,
        note=note.strip(),
        attachment=attachment,
        status=AppendOnlyEventModel.Status.DRAFT,
        source=AppendOnlyEventModel.Source.MANUAL,
        original_payload=payload,
        created_by=actor,
    )
    log_action(
        company=company,
        actor=actor,
        action="odometer_reading.created",
        entity_type="OdometerReading",
        entity_id=str(reading.pk),
        new_values=payload,
        reason="تسجيل قراءة عداد (مسودة)",
    )
    return reading


@transaction.atomic
def create_expense(
    *,
    company: Company,
    actor: User,
    truck: Truck,
    expense_date: date,
    amount: Decimal,
    department: str = Department.MAINTENANCE,
    sub_category: str = SubCategory.MAINT_PERIODIC,
    cost_bucket: str | None = None,
    entry_direction: str = EntryDirection.EXPENSE,
    category: str = Expense.Category.MAINTENANCE,
    odometer_km: int | None = None,
    vendor_name: str = "",
    note: str = "",
    attachment: Any = None,
) -> Expense:
    """Create a draft Expense or warehouse return event."""
    assert_user_role(
        actor,
        [UserRole.DATA_ENTRY, UserRole.REVIEWER, UserRole.OWNER],
        company=company,
    )
    _validate_truck_tenant(truck, company)

    if amount <= 0:
        raise ValidationError("قيمة المصروف يجب أن تكون أكبر من صفر.")

    resolved_bucket, resolved_direction = resolve_cost_bucket(
        department=department,
        cost_bucket=cost_bucket,
        entry_direction=entry_direction,
        sub_category=sub_category,
    )

    payload = {
        "truck_id": truck.pk,
        "expense_date": str(expense_date),
        "department": department,
        "sub_category": sub_category,
        "cost_bucket": resolved_bucket,
        "entry_direction": resolved_direction,
        "category": category,
        "amount": str(amount),
        "odometer_km": odometer_km,
        "vendor_name": vendor_name,
        "note": note,
    }
    expense = Expense.unscoped_objects.create(
        company=company,
        truck=truck,
        expense_date=expense_date,
        department=department,
        sub_category=sub_category,
        cost_bucket=resolved_bucket,
        entry_direction=resolved_direction,
        category=category,
        amount=amount,
        odometer_km=odometer_km,
        vendor_name=vendor_name.strip(),
        note=note.strip(),
        attachment=attachment,
        status=AppendOnlyEventModel.Status.DRAFT,
        source=AppendOnlyEventModel.Source.MANUAL,
        original_payload=payload,
        created_by=actor,
    )
    log_action(
        company=company,
        actor=actor,
        action="expense.created",
        entity_type="Expense",
        entity_id=str(expense.pk),
        new_values=payload,
        reason="تسجيل مصروف/مرتجع (مسودة)",
    )
    return expense


@transaction.atomic
def create_revenue_entry(
    *,
    company: Company,
    actor: User,
    entry_date: date,
    amount: Decimal,
    truck: Truck | None = None,
    period_month: date | None = None,
    note: str = "",
) -> RevenueEntry:
    """Create a draft RevenueEntry (reviewer or owner only)."""
    assert_user_role(actor, [UserRole.REVIEWER, UserRole.OWNER], company=company)
    if truck is not None:
        _validate_truck_tenant(truck, company)
    if amount <= 0:
        raise ValidationError("قيمة الإيراد يجب أن تكون أكبر من صفر.")

    normalized_month = (period_month or entry_date).replace(day=1)
    payload = {
        "truck_id": truck.pk if truck else None,
        "period_month": str(normalized_month),
        "entry_date": str(entry_date),
        "amount": str(amount),
        "note": note,
    }
    rev = RevenueEntry.unscoped_objects.create(
        company=company,
        truck=truck,
        period_month=normalized_month,
        entry_date=entry_date,
        amount=amount,
        note=note.strip(),
        status=AppendOnlyEventModel.Status.DRAFT,
        source=AppendOnlyEventModel.Source.MANUAL,
        original_payload=payload,
        created_by=actor,
    )
    log_action(
        company=company,
        actor=actor,
        action="revenue.created",
        entity_type="RevenueEntry",
        entity_id=str(rev.pk),
        new_values=payload,
        reason="تسجيل إيراد (مسودة)",
    )
    return rev


@transaction.atomic
def approve_entry(
    *,
    company: Company,
    actor: User,
    entry_type: str,
    entry_id: int,
) -> AppendOnlyEventModel:
    """Approve a draft operational or revenue entry (reviewer or owner only)."""
    assert_user_role(actor, [UserRole.REVIEWER, UserRole.OWNER], company=company)
    model_cls = ENTRY_MODEL_MAP.get(entry_type)
    if model_cls is None:
        raise ValidationError("نوع الحركة غير معروف.")

    qs = model_cls.objects.for_tenant(company)
    if entry_type != "rev":
        qs = qs.select_related("truck")
    entry = qs.get(pk=entry_id)

    if entry.status != AppendOnlyEventModel.Status.DRAFT:
        raise ValidationError("يمكن اعتماد المسودات فقط.")

    entry.status = AppendOnlyEventModel.Status.APPROVED
    entry.reviewed_by = actor
    entry.reviewed_at = timezone.now()
    entry.save(update_fields=["status", "reviewed_by", "reviewed_at", "updated_at"])

    entry_odo = getattr(entry, "odometer_km", None)
    truck = getattr(entry, "truck", None)
    if truck is not None and entry_odo and entry_odo > (truck.current_odometer or 0):
        truck.current_odometer = entry_odo
        truck.save(update_fields=["current_odometer", "updated_at"])

    log_action(
        company=company,
        actor=actor,
        action=f"{entry_type}.approved",
        entity_type=model_cls.__name__,
        entity_id=str(entry.pk),
        old_values={"status": "draft"},
        new_values={"status": "approved"},
        reason="اعتماد الحركة بعد المراجعة",
    )
    return entry


@transaction.atomic
def reverse_entry(
    *,
    company: Company,
    actor: User,
    entry_type: str,
    entry_id: int,
    reason: str,
) -> AppendOnlyEventModel:
    """Reverse/reject an operational or revenue entry with a mandatory reason."""
    assert_user_role(actor, [UserRole.REVIEWER, UserRole.OWNER], company=company)
    if not reason or not reason.strip():
        raise ValidationError("يجب إدخال سبب واضح للعكس أو الرفض.")

    model_cls = ENTRY_MODEL_MAP.get(entry_type)
    if model_cls is None:
        raise ValidationError("نوع الحركة غير معروف.")

    entry = model_cls.objects.for_tenant(company).get(pk=entry_id)
    if entry.status == AppendOnlyEventModel.Status.REVERSED:
        raise ValidationError("هذه الحركة معكوسة بالفعل.")

    old_status = entry.status
    now = timezone.now()
    entry.status = AppendOnlyEventModel.Status.REVERSED
    entry.reviewed_by = actor
    entry.reviewed_at = now
    entry.reversal_reason = reason.strip()
    entry.save(
        update_fields=["status", "reviewed_by", "reviewed_at", "reversal_reason", "updated_at"]
    )

    reversal_id: int | None = None
    if old_status == AppendOnlyEventModel.Status.APPROVED:
        reversal_kwargs: dict[str, Any] = {
            "company": company,
            "status": AppendOnlyEventModel.Status.REVERSED,
            "source": entry.source,
            "original_payload": {"reversed_of_id": entry.pk, "reason": reason.strip()},
            "created_by": actor,
            "reviewed_by": actor,
            "reviewed_at": now,
            "reversed_of": entry,
            "reversal_reason": reason.strip(),
        }
        if isinstance(entry, FuelRecord):
            reversal_kwargs.update(
                truck=entry.truck,
                fill_date=entry.fill_date,
                odometer_km=entry.odometer_km,
                liters=-entry.liters,
                amount=-entry.amount,
                fill_type=entry.fill_type,
                vendor_name=entry.vendor_name,
            )
        elif isinstance(entry, OdometerReading):
            reversal_kwargs.update(
                truck=entry.truck,
                reading_date=entry.reading_date,
                odometer_km=entry.odometer_km,
            )
        elif isinstance(entry, Expense):
            reversal_kwargs.update(
                truck=entry.truck,
                expense_date=entry.expense_date,
                department=entry.department,
                sub_category=entry.sub_category,
                cost_bucket=entry.cost_bucket,
                entry_direction=entry.entry_direction,
                amount=-entry.amount,
                vendor_name=entry.vendor_name,
            )
        elif isinstance(entry, RevenueEntry):
            reversal_kwargs.update(
                truck=entry.truck,
                period_month=entry.period_month,
                entry_date=entry.entry_date,
                amount=-entry.amount,
            )
        rev_obj = model_cls.unscoped_objects.create(**reversal_kwargs)
        reversal_id = rev_obj.pk

    log_action(
        company=company,
        actor=actor,
        action=f"{entry_type}.reversed",
        entity_type=model_cls.__name__,
        entity_id=str(entry.pk),
        old_values={"status": old_status},
        new_values={"status": "reversed", "reversal_entry_id": reversal_id},
        reason=reason.strip(),
    )
    return entry
