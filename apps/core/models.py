"""Shared abstract base models enforcing multi-tenancy and append-only invariants."""

from typing import Any

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.tenants.managers import TenantScopedManager, TenantUnscopedManager


class TimeStampedModel(models.Model):
    """Abstract base model with creation and modification timestamps."""

    created_at = models.DateTimeField("تاريخ الإنشاء", auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField("تاريخ التحديث", auto_now=True)

    class Meta:
        abstract = True


class TenantScopedModel(TimeStampedModel):
    """Abstract base model for all tenant-owned business entities."""

    company = models.ForeignKey(
        "tenants.Company",
        verbose_name="الشركة",
        on_delete=models.PROTECT,
        db_index=True,
        related_name="%(app_label)s_%(class)s_set",
    )

    objects = TenantScopedManager()
    unscoped_objects = TenantUnscopedManager()

    class Meta:
        abstract = True


class AppendOnlyEventModel(TenantScopedModel):
    """
    Abstract base model for financial/operational events.

    Enforces:
    - Status lifecycle: draft -> approved -> reversed
    - Provenance fields: source, original_payload, created_by, reviewed_by, reviewed_at
    - No hard deletes at the model level
    """

    class Status(models.TextChoices):
        DRAFT = "draft", "مسودة"
        APPROVED = "approved", "معتمد"
        REVERSED = "reversed", "معكوس"

    class Source(models.TextChoices):
        MANUAL = "manual", "إدخال يدوي"
        WHATSAPP = "whatsapp", "واتساب"
        EXCEL_IMPORT = "excel_import", "استيراد إكسل"

    status = models.CharField(
        "الحالة",
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        db_index=True,
    )
    source = models.CharField(
        "المصدر",
        max_length=20,
        choices=Source.choices,
        default=Source.MANUAL,
    )
    original_payload = models.JSONField("البيانات الأصلية", default=dict, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="أنشئ بواسطة",
        on_delete=models.PROTECT,
        related_name="%(app_label)s_%(class)s_created",
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="روجع بواسطة",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="%(app_label)s_%(class)s_reviewed",
    )
    reviewed_at = models.DateTimeField("تاريخ المراجعة", null=True, blank=True)
    reversed_of = models.ForeignKey(
        "self",
        verbose_name="قيد عكسي لـ",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="reversal_entries",
    )
    reversal_reason = models.TextField("سبب العكس/التعديل", blank=True)

    class Meta:
        abstract = True

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        raise ValidationError("لا يمكن حذف السجلات المالية والتشغيلية؛ يجب إنشاء قيد عكسي.")
