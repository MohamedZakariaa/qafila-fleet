from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from apps.accounts.models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("username", "full_name_ar", "company", "role", "is_active")
    list_filter = ("role", "company", "is_active")
    fieldsets = BaseUserAdmin.fieldsets + (
        ("بيانات الشركة والصلاحيات", {"fields": ("company", "role", "full_name_ar")}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ("بيانات الشركة والصلاحيات", {"fields": ("company", "role", "full_name_ar")}),
    )
