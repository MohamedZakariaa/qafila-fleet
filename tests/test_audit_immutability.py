"""Tests proving AuditLog immutability and automatic service-layer audit trails."""

import pytest
from django.core.exceptions import ValidationError

from apps.accounts.models import User
from apps.audit.models import AuditLog
from apps.audit.services import log_action
from apps.tenants.context import tenant_context
from apps.tenants.models import Company
from apps.tenants.services import update_company_settings


@pytest.mark.django_db
def test_audit_log_cannot_be_updated_or_deleted(company_a: Company, owner_a: User) -> None:
    entry = log_action(
        company=company_a,
        actor=owner_a,
        action="test.immutable",
        entity_type="Truck",
        entity_id="42",
        reason="اختبار عدم قابلية التعديل",
    )

    entry.reason = "محاولة تزوير"
    with pytest.raises(ValidationError):
        entry.save()

    with pytest.raises(ValidationError):
        entry.delete()

    with tenant_context(company_a):
        with pytest.raises(ValidationError):
            AuditLog.objects.filter(pk=entry.pk).update(reason="محاولة تعديل جماعي")

        with pytest.raises(ValidationError):
            AuditLog.objects.filter(pk=entry.pk).delete()


@pytest.mark.django_db
def test_update_company_settings_records_audit_log(company_a: Company, owner_a: User) -> None:
    updated = update_company_settings(
        company=company_a,
        actor=owner_a,
        settings_patch={"fuel_variance_pct": 12},
        reason="معايرة مبدئية لاستهلاك الوقود",
    )
    assert updated.get_setting("fuel_variance_pct") == 12

    with tenant_context(company_a):
        audit = AuditLog.objects.filter(
            action="company.settings_updated",
            entity_id=str(company_a.pk),
        ).first()
        assert audit is not None
        assert audit.actor_id == owner_a.pk
        assert audit.old_values["fuel_variance_pct"] == 15
        assert audit.new_values["fuel_variance_pct"] == 12
        assert audit.reason == "معايرة مبدئية لاستهلاك الوقود"
