from django.contrib import admin
from django.http import HttpRequest

from apps.audit.models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "company", "actor", "action", "entity_type", "entity_id")
    list_filter = ("company", "action", "entity_type")
    search_fields = ("entity_id", "reason", "actor__username")
    readonly_fields = (
        "company",
        "actor",
        "action",
        "entity_type",
        "entity_id",
        "old_values",
        "new_values",
        "reason",
        "ip_address",
        "created_at",
        "updated_at",
    )

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    def has_change_permission(self, request: HttpRequest, obj: object = None) -> bool:
        return False

    def has_delete_permission(self, request: HttpRequest, obj: object = None) -> bool:
        return False
