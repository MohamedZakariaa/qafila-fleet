"""Service layer for Company (tenant) creation and configuration."""

from typing import TYPE_CHECKING, Any

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction

from apps.tenants.models import DEFAULT_COMPANY_SETTINGS, Company, default_company_settings

if TYPE_CHECKING:
    from apps.accounts.models import User


def create_company(*, name: str, slug: str, settings: dict[str, Any] | None = None) -> Company:
    """Create a new tenant Company with validated default settings."""
    merged_settings = default_company_settings()
    if settings:
        merged_settings.update(settings)
    return Company.objects.create(name=name, slug=slug, settings=merged_settings)


@transaction.atomic
def update_company_settings(
    *,
    company: Company,
    actor: "User",
    settings_patch: dict[str, Any],
    reason: str = "",
) -> Company:
    """Update per-tenant operational thresholds (owner only) and record an AuditLog."""
    from apps.accounts.models import UserRole
    from apps.audit.services import log_action

    if actor.company_id != company.pk or actor.role != UserRole.OWNER:
        raise PermissionDenied("فقط مالك الشركة يمكنه تعديل إعدادات الشركة.")

    if not settings_patch:
        raise ValidationError("لا توجد إعدادات للتحديث.")

    unknown_keys = set(settings_patch.keys()) - set(DEFAULT_COMPANY_SETTINGS.keys())
    if unknown_keys:
        raise ValidationError(f"مفاتيح إعدادات غير معروفة: {', '.join(sorted(unknown_keys))}")

    old_settings = dict(company.settings or {})
    new_settings = {**default_company_settings(), **old_settings, **settings_patch}
    company.settings = new_settings
    company.save(update_fields=["settings", "updated_at"])

    log_action(
        company=company,
        actor=actor,
        action="company.settings_updated",
        entity_type="Company",
        entity_id=str(company.pk),
        old_values=old_settings,
        new_values=new_settings,
        reason=reason or "تحديث إعدادات الشركة",
    )
    return company
