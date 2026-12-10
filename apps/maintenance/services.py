"""Service layer for logging preventive maintenance."""

from datetime import date
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction

from apps.accounts.models import User, UserRole
from apps.audit.services import log_action
from apps.core.models import AppendOnlyEventModel
from apps.core.permissions import assert_user_role
from apps.fleet.models import Truck
from apps.maintenance.models import MaintenanceRecord
from apps.tenants.models import Company


@transaction.atomic
def log_maintenance_service(
    *,
    company: Company,
    actor: User,
    truck: Truck,
    service_date: date,
    odometer_km: int,
    service_type: str = "صيانة دورية",
    cost_amount: Decimal = Decimal("0"),
    next_due_odometer: int | None = None,
    note: str = "",
) -> MaintenanceRecord:
    """Log a preventive maintenance service and update the truck's next service odometer."""
    assert_user_role(
        actor,
        [UserRole.DATA_ENTRY, UserRole.REVIEWER, UserRole.OWNER],
        company=company,
    )
    if truck.company_id != company.pk:
        raise ValueError("الشاحنة المحددة لا تنتمي لنفس الشركة.")

    cur_odo = truck.current_odometer or 0
    if odometer_km < cur_odo:
        raise ValidationError(
            f"قراءة العداد ({odometer_km}) أقل من العداد الحالي للشاحنة ({cur_odo})."
        )

    computed_next = next_due_odometer or (odometer_km + 10000)
    if computed_next <= odometer_km:
        raise ValidationError("الموعد القادم للصيانة يجب أن يكون أكبر من قراءة العداد الحالية.")

    payload = {
        "truck_id": truck.pk,
        "service_date": str(service_date),
        "odometer_km": odometer_km,
        "service_type": service_type,
        "cost_amount": str(cost_amount),
        "next_due_odometer": computed_next,
    }
    record = MaintenanceRecord.unscoped_objects.create(
        company=company,
        truck=truck,
        service_date=service_date,
        odometer_km=odometer_km,
        service_type=service_type.strip(),
        cost_amount=cost_amount,
        next_due_odometer=computed_next,
        note=note.strip(),
        status=AppendOnlyEventModel.Status.APPROVED,
        source=AppendOnlyEventModel.Source.MANUAL,
        original_payload=payload,
        created_by=actor,
        reviewed_by=actor,
    )

    truck.current_odometer = max(truck.current_odometer or 0, odometer_km)
    truck.next_service_odometer = computed_next
    truck.save(update_fields=["current_odometer", "next_service_odometer", "updated_at"])

    log_action(
        company=company,
        actor=actor,
        action="maintenance.logged",
        entity_type="MaintenanceRecord",
        entity_id=str(record.pk),
        new_values=payload,
        reason=f"تسجيل صيانة للشاحنة {truck.code}",
    )
    return record
