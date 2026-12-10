"""Centralized tenant-scoped QuerySet and Manager."""

from typing import TYPE_CHECKING, Any

from django.core.exceptions import PermissionDenied
from django.db import models

from apps.tenants.context import get_current_tenant

if TYPE_CHECKING:
    from apps.tenants.models import Company


class TenantQuerySet(models.QuerySet):
    """QuerySet providing explicit tenant filtering."""

    def for_tenant(self, company: "Company") -> "TenantQuerySet":
        if company is None:
            raise ValueError("يجب تحديد الشركة (المستأجر) للاستعلام.")
        active_tenant = get_current_tenant()
        if active_tenant is not None and active_tenant.pk != company.pk:
            raise PermissionDenied("غير مسموح بالوصول إلى بيانات شركة أخرى.")
        return self.filter(company_id=company.pk)


class TenantScopedManager(models.Manager):
    """
    Fail-closed manager that automatically scopes queries to the active tenant.

    - When an active tenant is bound in contextvars, all queries are filtered to it.
    - When no tenant is bound, `.all()` returns `.none()` to prevent accidental leaks.
    - Calling `.for_tenant(company)` explicitly scopes to `company` (and still
      rejects cross-tenant access if a different tenant is currently active).
    """

    queryset_class = TenantQuerySet

    def get_queryset(self) -> TenantQuerySet:
        qs = self.queryset_class(self.model, using=self._db)
        tenant = get_current_tenant()
        if tenant is None:
            return qs.none()
        return qs.filter(company_id=tenant.pk)

    def for_tenant(self, company: "Company") -> TenantQuerySet:
        if company is None:
            raise ValueError("يجب تحديد الشركة (المستأجر) للاستعلام.")
        active_tenant = get_current_tenant()
        if active_tenant is not None and active_tenant.pk != company.pk:
            raise PermissionDenied("غير مسموح بالوصول إلى بيانات شركة أخرى.")
        return self.queryset_class(self.model, using=self._db).filter(company_id=company.pk)


class TenantUnscopedManager(models.Manager):
    """Explicit unscoped manager reserved for migrations, admin, and test fixtures."""

    def get_queryset(self) -> TenantQuerySet:
        return TenantQuerySet(self.model, using=self._db)

    def create(self, **kwargs: Any) -> Any:
        return super().create(**kwargs)
