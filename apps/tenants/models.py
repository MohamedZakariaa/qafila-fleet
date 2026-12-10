"""Company (Tenant) model and per-tenant configurable settings."""

from decimal import Decimal
from typing import Any

from django.db import models

DEFAULT_COMPANY_SETTINGS: dict[str, Any] = {
    "fuel_variance_pct": 15,
    "missing_data_days_threshold": 2,
    "large_expense_approval_limit": 5000,
    "maintenance_km_warning_buffer": 1000,
    "maintenance_days_warning_buffer": 14,
    "max_maintenance_cost_per_km": "6.00",
    "min_fuel_km_per_liter": "2.50",
    "max_oc_pct_of_revenue": "50.00",
    "max_licensing_pct_of_revenue": "5.00",
    "max_maintenance_pct_of_revenue": "25.00",
    "min_net_profit_pct": "20.00",
    "document_expiry_warning_days": 30,
}


def default_company_settings() -> dict[str, Any]:
    """Return a fresh copy of default per-tenant operational settings."""
    return dict(DEFAULT_COMPANY_SETTINGS)


class Company(models.Model):
    """Represents a fleet-owning tenant company."""

    name = models.CharField("اسم الشركة", max_length=200)
    slug = models.SlugField("المعرّف المختصر", max_length=100, unique=True)
    is_active = models.BooleanField("نشطة", default=True, db_index=True)
    settings = models.JSONField("إعدادات الشركة", default=default_company_settings, blank=True)
    created_at = models.DateTimeField("تاريخ الإنشاء", auto_now_add=True)
    updated_at = models.DateTimeField("تاريخ التحديث", auto_now=True)

    class Meta:
        verbose_name = "شركة"
        verbose_name_plural = "الشركات"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name

    def get_setting(self, key: str, default: Any = None) -> Any:
        """Read a tenant setting with fallback to DEFAULT_COMPANY_SETTINGS."""
        if isinstance(self.settings, dict) and key in self.settings:
            return self.settings[key]
        if key in DEFAULT_COMPANY_SETTINGS:
            return DEFAULT_COMPANY_SETTINGS[key]
        return default

    def get_decimal_setting(self, key: str, default: str = "0") -> Decimal:
        """Read a numeric threshold setting as Decimal."""
        val = self.get_setting(key, default)
        return Decimal(str(val))

    def get_int_setting(self, key: str, default: int = 0) -> int:
        """Read an integer setting cleanly."""
        val = self.get_setting(key, default)
        try:
            return int(val)
        except (ValueError, TypeError):
            return default
