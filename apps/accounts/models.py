"""Custom User model with tenant binding and RBAC roles."""

from django.contrib.auth.models import AbstractUser
from django.db import models


class UserRole(models.TextChoices):
    DATA_ENTRY = "data_entry", "مدخل بيانات"
    REVIEWER = "reviewer", "مراجع / محاسب"
    OWNER = "owner", "مالك / مدير"


class User(AbstractUser):
    """Tenant-bound user with explicit RBAC role."""

    company = models.ForeignKey(
        "tenants.Company",
        verbose_name="الشركة",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        db_index=True,
        related_name="users",
    )
    role = models.CharField(
        "الدور الوظيفي",
        max_length=20,
        choices=UserRole.choices,
        default=UserRole.DATA_ENTRY,
        db_index=True,
    )
    full_name_ar = models.CharField("الاسم الكامل", max_length=150, blank=True)

    class Meta:
        verbose_name = "مستخدم"
        verbose_name_plural = "المستخدمون"

    def __str__(self) -> str:
        display = self.full_name_ar or self.username
        if self.company_id:
            return f"{display} ({self.get_role_display()})"
        return display

    @property
    def display_name(self) -> str:
        return self.full_name_ar or self.get_full_name() or self.username

    @property
    def is_data_entry(self) -> bool:
        return self.role == UserRole.DATA_ENTRY

    @property
    def is_reviewer(self) -> bool:
        return self.role == UserRole.REVIEWER

    @property
    def is_owner(self) -> bool:
        return self.role == UserRole.OWNER

    @property
    def can_approve(self) -> bool:
        return self.role in (UserRole.REVIEWER, UserRole.OWNER)

    @property
    def can_view_management(self) -> bool:
        return self.role in (UserRole.REVIEWER, UserRole.OWNER)

    @property
    def can_view_audit(self) -> bool:
        return self.role == UserRole.OWNER
