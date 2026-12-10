"""Service layer for Truck and Driver creation."""

from decimal import Decimal, InvalidOperation
from typing import BinaryIO

from django.db import transaction
from openpyxl import load_workbook

from apps.accounts.models import User, UserRole
from apps.audit.services import log_action
from apps.core.permissions import assert_user_role
from apps.fleet.models import Driver, Truck
from apps.tenants.models import Company


@transaction.atomic
def create_driver(
    *,
    company: Company,
    actor: User,
    name: str,
    phone: str = "",
    license_number: str = "",
) -> Driver:
    """Create a driver scoped to `company` and record an AuditLog entry."""
    assert_user_role(
        actor,
        [UserRole.DATA_ENTRY, UserRole.REVIEWER, UserRole.OWNER],
        company=company,
    )
    driver = Driver.unscoped_objects.create(
        company=company,
        name=name.strip(),
        phone=phone.strip(),
        license_number=license_number.strip(),
    )
    log_action(
        company=company,
        actor=actor,
        action="driver.created",
        entity_type="Driver",
        entity_id=str(driver.pk),
        new_values={"name": driver.name, "phone": driver.phone},
        reason="إضافة سائق جديد",
    )
    return driver


@transaction.atomic
def create_truck(
    *,
    company: Company,
    actor: User,
    code: str,
    plate_number: str,
    model_name: str,
    unit_type: str = Truck.UnitType.TRUCK,
    driver: Driver | None = None,
    tank_capacity_liters: int | None = 600,
    usual_km_per_liter: Decimal | None = Decimal("2.80"),
    current_odometer: int | None = 0,
    next_service_odometer: int | None = 10000,
    license_expiry_date: object = None,
    insurance_expiry_date: object = None,
    insurance_company: str = "",
) -> Truck:
    """Create a truck or trailer scoped to `company` and record an AuditLog entry."""
    assert_user_role(
        actor,
        [UserRole.DATA_ENTRY, UserRole.REVIEWER, UserRole.OWNER],
        company=company,
    )
    if driver is not None and driver.company_id != company.pk:
        raise ValueError("السائق المحدد لا ينتمي لنفس الشركة.")

    if unit_type == Truck.UnitType.TRAILER:
        tank_capacity_liters = None
        usual_km_per_liter = None
        if current_odometer == 0:
            current_odometer = None
        if next_service_odometer == 10000:
            next_service_odometer = None

    truck = Truck.unscoped_objects.create(
        company=company,
        unit_type=unit_type,
        code=code.strip().upper(),
        plate_number=plate_number.strip(),
        model_name=model_name.strip(),
        driver=driver,
        tank_capacity_liters=tank_capacity_liters,
        usual_km_per_liter=usual_km_per_liter,
        current_odometer=current_odometer,
        next_service_odometer=next_service_odometer,
        license_expiry_date=license_expiry_date,
        insurance_expiry_date=insurance_expiry_date,
        insurance_company=insurance_company.strip(),
    )
    log_action(
        company=company,
        actor=actor,
        action="truck.created",
        entity_type="Truck",
        entity_id=str(truck.pk),
        new_values={
            "unit_type": truck.unit_type,
            "code": truck.code,
            "plate_number": truck.plate_number,
            "current_odometer": truck.current_odometer,
        },
        reason="إضافة وحدة جديدة للأسطول",
    )
    return truck


@transaction.atomic
def update_truck(
    *,
    company: Company,
    actor: User,
    truck: Truck,
    plate_number: str,
    model_name: str,
    unit_type: str = Truck.UnitType.TRUCK,
    driver: Driver | None = None,
    tank_capacity_liters: int | None = 600,
    usual_km_per_liter: Decimal | None = Decimal("2.80"),
    next_service_odometer: int | None = 10000,
    license_expiry_date: object = None,
    insurance_expiry_date: object = None,
    insurance_company: str = "",
    status: str = Truck.Status.ACTIVE,
) -> Truck:
    """Update editable truck/trailer details and record an AuditLog."""
    assert_user_role(
        actor,
        [UserRole.DATA_ENTRY, UserRole.REVIEWER, UserRole.OWNER],
        company=company,
    )
    if truck.company_id != company.pk:
        raise ValueError("الشاحنة المحددة لا تنتمي لنفس الشركة.")
    if driver is not None and driver.company_id != company.pk:
        raise ValueError("السائق المحدد لا ينتمي لنفس الشركة.")

    old_values = {
        "unit_type": truck.unit_type,
        "plate_number": truck.plate_number,
        "model_name": truck.model_name,
        "driver_id": truck.driver_id,
        "tank_capacity_liters": truck.tank_capacity_liters,
        "usual_km_per_liter": str(truck.usual_km_per_liter),
        "next_service_odometer": truck.next_service_odometer,
        "license_expiry_date": str(truck.license_expiry_date or ""),
        "insurance_expiry_date": str(truck.insurance_expiry_date or ""),
        "insurance_company": truck.insurance_company,
        "status": truck.status,
    }

    truck.unit_type = unit_type
    truck.plate_number = plate_number.strip()
    truck.model_name = model_name.strip()
    truck.driver = driver
    truck.tank_capacity_liters = tank_capacity_liters
    truck.usual_km_per_liter = usual_km_per_liter
    truck.next_service_odometer = next_service_odometer
    truck.license_expiry_date = license_expiry_date
    truck.insurance_expiry_date = insurance_expiry_date
    truck.insurance_company = insurance_company.strip()
    truck.status = status
    truck.save(
        update_fields=[
            "unit_type",
            "plate_number",
            "model_name",
            "driver",
            "tank_capacity_liters",
            "usual_km_per_liter",
            "next_service_odometer",
            "license_expiry_date",
            "insurance_expiry_date",
            "insurance_company",
            "status",
            "updated_at",
        ]
    )

    new_values = {
        "unit_type": truck.unit_type,
        "plate_number": truck.plate_number,
        "model_name": truck.model_name,
        "driver_id": truck.driver_id,
        "tank_capacity_liters": truck.tank_capacity_liters,
        "usual_km_per_liter": str(truck.usual_km_per_liter),
        "next_service_odometer": truck.next_service_odometer,
        "license_expiry_date": str(truck.license_expiry_date or ""),
        "insurance_expiry_date": str(truck.insurance_expiry_date or ""),
        "insurance_company": truck.insurance_company,
        "status": truck.status,
    }
    log_action(
        company=company,
        actor=actor,
        action="truck.updated",
        entity_type="Truck",
        entity_id=str(truck.pk),
        old_values=old_values,
        new_values=new_values,
        reason=f"تحديث بيانات الشاحنة {truck.code}",
    )
    return truck


@transaction.atomic
def import_trucks_from_xlsx(
    *,
    company: Company,
    actor: User,
    file_obj: BinaryIO,
) -> tuple[int, int]:
    """
    Bulk-import Trucks (and auto-create Drivers by name) from an Excel (.xlsx) file.

    Returns `(created_count, skipped_count)`.
    """
    assert_user_role(
        actor,
        [UserRole.DATA_ENTRY, UserRole.REVIEWER, UserRole.OWNER],
        company=company,
    )
    wb = load_workbook(file_obj, read_only=True, data_only=True)
    ws = wb.active
    rows_iter = ws.iter_rows(values_only=True)
    header_row = next(rows_iter, None)
    if not header_row:
        return 0, 0

    created = 0
    skipped = 0
    driver_cache: dict[str, Driver] = {
        d.name.strip(): d for d in Driver.objects.for_tenant(company)
    }
    existing_codes = set(Truck.objects.for_tenant(company).values_list("code", flat=True))

    def _int_val(r: tuple[object, ...], idx: int, default: int) -> int:
        if len(r) <= idx or r[idx] is None or str(r[idx]).strip() == "":
            return default
        try:
            return max(0, int(float(str(r[idx]))))
        except (ValueError, TypeError):
            return default

    def _dec_val(r: tuple[object, ...], idx: int, default: str) -> Decimal:
        if len(r) <= idx or r[idx] is None or str(r[idx]).strip() == "":
            return Decimal(default)
        try:
            return Decimal(str(r[idx]))
        except (InvalidOperation, ValueError):
            return Decimal(default)

    for row in rows_iter:
        if not row or not row[0]:
            continue
        code = str(row[0]).strip().upper()
        if not code or code in existing_codes:
            skipped += 1
            continue

        plate = str(row[1] or "").strip() if len(row) > 1 else ""
        model_name = str(row[2] or "Heavy Truck").strip() if len(row) > 2 else "Heavy Truck"
        driver_name = str(row[3] or "").strip() if len(row) > 3 else ""

        driver_obj = None
        if driver_name:
            driver_obj = driver_cache.get(driver_name)
            if driver_obj is None:
                driver_obj = create_driver(company=company, actor=actor, name=driver_name)
                driver_cache[driver_name] = driver_obj

        tank = _int_val(row, 4, 600) or 600
        usual = _dec_val(row, 5, "2.80")
        odo = _int_val(row, 6, 0)
        next_srv = _int_val(row, 7, odo + 10000)

        create_truck(
            company=company,
            actor=actor,
            code=code,
            plate_number=plate or code,
            model_name=model_name or "Heavy Truck",
            driver=driver_obj,
            tank_capacity_liters=tank,
            usual_km_per_liter=usual,
            current_odometer=odo,
            next_service_odometer=next_srv,
        )
        existing_codes.add(code)
        created += 1

    log_action(
        company=company,
        actor=actor,
        action="truck.excel_imported",
        entity_type="Company",
        entity_id=str(company.pk),
        new_values={"created": created, "skipped": skipped},
        reason="استيراد شاحنات وسائقين من ملف Excel",
    )
    return created, skipped
