"""Immutable tenant-scoped AuditLog model."""

from typing import Any

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.core.models import TenantScopedModel
from apps.tenants.managers import TenantQuerySet, TenantScopedManager, TenantUnscopedManager


class ImmutableAuditQuerySet(TenantQuerySet):
    """QuerySet that blocks bulk updates and bulk deletes on AuditLog."""

    def update(self, **kwargs: Any) -> int:
        raise ValidationError("سجل التدقيق غير قابل للتعديل.")

    def delete(self) -> tuple[int, dict[str, int]]:
        raise ValidationError("سجل التدقيق غير قابل للحذف.")


class ImmutableAuditManager(TenantScopedManager):
    queryset_class = ImmutableAuditQuerySet


class ImmutableAuditUnscopedManager(TenantUnscopedManager):
    def get_queryset(self) -> ImmutableAuditQuerySet:
        return ImmutableAuditQuerySet(self.model, using=self._db)


class AuditLog(TenantScopedModel):
    """
    Append-only, immutable audit trail for all sensitive actions.

    Cannot be updated or deleted once persisted.
    """

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="المستخدم",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="audit_logs",
    )
    action = models.CharField("الإجراء", max_length=100, db_index=True)
    entity_type = models.CharField("نوع الكيان", max_length=100, db_index=True)
    entity_id = models.CharField("معرّف الكيان", max_length=64, db_index=True)
    old_values = models.JSONField("القيم السابقة", default=dict, blank=True)
    new_values = models.JSONField("القيم الجديدة", default=dict, blank=True)
    reason = models.TextField("السبب", blank=True)
    ip_address = models.GenericIPAddressField("عنوان IP", null=True, blank=True)

    objects = ImmutableAuditManager()
    unscoped_objects = ImmutableAuditUnscopedManager()

    class Meta:
        verbose_name = "سجل تدقيق"
        verbose_name_plural = "سجل التدقيق"
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["company", "-created_at"]),
            models.Index(fields=["company", "entity_type", "entity_id"]),
        ]

    def __str__(self) -> str:
        return f"[{self.company_id}] {self.action} ({self.entity_type}:{self.entity_id})"

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.pk is not None and AuditLog.unscoped_objects.filter(pk=self.pk).exists():
            raise ValidationError("لا يمكن تعديل سجل التدقيق بعد إنشائه.")
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        raise ValidationError("لا يمكن حذف سجل التدقيق.")
