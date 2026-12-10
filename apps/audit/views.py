"""Audit log views (Owner only, strictly tenant-scoped)."""

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render

from apps.accounts.models import UserRole
from apps.audit.models import AuditLog
from apps.core.context_processors import get_ui_lang
from apps.core.exports import build_xlsx_response
from apps.core.permissions import require_roles


@require_roles(UserRole.OWNER)
def audit_log_list(request: HttpRequest) -> HttpResponse:
    """Display recent immutable audit entries for the authenticated owner's company."""
    logs = AuditLog.objects.for_tenant(request.tenant).select_related("actor")[:100]
    return render(
        request,
        "audit/audit_log_list.html",
        {
            "active_nav": "audit",
            "logs": logs,
        },
    )


@require_roles(UserRole.OWNER)
def audit_log_export(request: HttpRequest) -> HttpResponse:
    """Export tenant audit log entries to Excel (.xlsx) — owner only."""
    is_en = get_ui_lang(request) == "en"
    logs = AuditLog.objects.for_tenant(request.tenant).select_related("actor")[:500]
    headers = (
        ["Timestamp", "Actor", "Action", "Entity Type", "Entity ID", "Reason"]
        if is_en
        else ["التاريخ والوقت", "المستخدم", "الإجراء", "نوع الكيان", "المعرّف", "السبب"]
    )
    rows = [
        [
            log.created_at.strftime("%Y-%m-%d %H:%M"),
            log.actor.display_name if log.actor else "System",
            log.action,
            log.entity_type,
            log.entity_id,
            log.reason,
        ]
        for log in logs
    ]
    return build_xlsx_response(
        filename=f"audit-log-{request.tenant.slug}.xlsx",
        sheets=[("Audit Log" if is_en else "سجل التدقيق", headers, rows)],
        rtl=not is_en,
    )
