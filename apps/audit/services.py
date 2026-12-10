"""Service layer for recording immutable audit log entries."""

from typing import TYPE_CHECKING, Any

from apps.audit.models import AuditLog
from apps.tenants.models import Company

if TYPE_CHECKING:
    from apps.accounts.models import User


def log_action(
    *,
    company: Company,
    actor: "User | None",
    action: str,
    entity_type: str,
    entity_id: str,
    old_values: dict[str, Any] | None = None,
    new_values: dict[str, Any] | None = None,
    reason: str = "",
    ip_address: str | None = None,
) -> AuditLog:
    """Create an immutable AuditLog entry scoped to `company`."""
    if actor is not None and actor.company_id is not None and actor.company_id != company.pk:
        raise ValueError("لا يمكن تسجيل إجراء لمستخدم من شركة أخرى.")

    return AuditLog.unscoped_objects.create(
        company=company,
        actor=actor,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        old_values=old_values or {},
        new_values=new_values or {},
        reason=reason,
        ip_address=ip_address,
    )
