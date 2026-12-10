"""Mandatory automated cross-tenant isolation tests (ORM, HTTP, and Service layers)."""

import pytest
from django.core.exceptions import PermissionDenied
from django.test import Client
from django.urls import reverse

from apps.accounts.models import User
from apps.audit.models import AuditLog
from apps.audit.services import log_action
from apps.tenants.context import tenant_context
from apps.tenants.models import Company
from apps.tenants.services import update_company_settings


@pytest.mark.django_db
def test_queryset_fail_closed_without_tenant_context(company_a: Company, owner_a: User) -> None:
    log_action(
        company=company_a,
        actor=owner_a,
        action="test.event",
        entity_type="Test",
        entity_id="1",
    )
    assert AuditLog.objects.count() == 0
    assert AuditLog.unscoped_objects.count() >= 1


@pytest.mark.django_db
def test_orm_queryset_scoped_to_active_tenant(
    company_a: Company, company_b: Company, owner_a: User, owner_b: User
) -> None:
    log_a = log_action(
        company=company_a,
        actor=owner_a,
        action="tenant_a.secret_event",
        entity_type="Truck",
        entity_id="A-100",
        reason="بيانات خاصة بالشركة الأولى",
    )
    log_b = log_action(
        company=company_b,
        actor=owner_b,
        action="tenant_b.secret_event",
        entity_type="Truck",
        entity_id="B-200",
        reason="بيانات خاصة بالشركة الثانية",
    )

    with tenant_context(company_a):
        visible_ids = list(AuditLog.objects.values_list("id", flat=True))
        assert log_a.id in visible_ids
        assert log_b.id not in visible_ids

        with pytest.raises(PermissionDenied):
            AuditLog.objects.for_tenant(company_b)


@pytest.mark.django_db
def test_http_audit_view_isolates_tenants(
    client: Client,
    company_a: Company,
    company_b: Company,
    owner_a: User,
    owner_b: User,
) -> None:
    log_action(
        company=company_a,
        actor=owner_a,
        action="tenant_a.only",
        entity_type="Company",
        entity_id="A-999",
        reason="سبب خاص بالأولى",
    )
    log_action(
        company=company_b,
        actor=owner_b,
        action="tenant_b.only",
        entity_type="Company",
        entity_id="B-999",
        reason="سبب سري للشركة الثانية",
    )

    client.force_login(owner_a)
    response = client.get(reverse("audit:list"))

    assert response.status_code == 200
    body = response.content.decode("utf-8")
    assert "tenant_a.only" in body
    assert "سبب خاص بالأولى" in body
    assert "tenant_b.only" not in body
    assert "سبب سري للشركة الثانية" not in body


@pytest.mark.django_db
def test_service_layer_blocks_cross_tenant_mutations(
    company_a: Company, company_b: Company, owner_a: User
) -> None:
    with pytest.raises(PermissionDenied):
        update_company_settings(
            company=company_b,
            actor=owner_a,
            settings_patch={"fuel_variance_pct": 25},
        )

    with pytest.raises(ValueError):
        log_action(
            company=company_b,
            actor=owner_a,
            action="cross_tenant.attempt",
            entity_type="Company",
            entity_id=str(company_b.pk),
        )
