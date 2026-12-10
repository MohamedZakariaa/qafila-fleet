"""Action Center views (Reviewer & Owner only)."""

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from apps.accounts.models import UserRole
from apps.alerts.models import Alert
from apps.alerts.services import run_alerts_for_company, tag_alert_feedback
from apps.core.permissions import require_roles


@require_roles(UserRole.REVIEWER, UserRole.OWNER)
def action_center(request: HttpRequest) -> HttpResponse:
    """Display open and reviewed alerts with reviewer feedback tagging."""
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "run_rules":
            created = run_alerts_for_company(request.tenant)
            messages.success(request, f"تم فحص القواعد: {created} تنبيه جديد.")
            return redirect("alerts:center")

        alert_id = request.POST.get("alert_id")
        feedback = request.POST.get("feedback", "")
        note = request.POST.get("note", "")
        alert = get_object_or_404(Alert.objects.for_tenant(request.tenant), pk=alert_id)
        try:
            tag_alert_feedback(
                company=request.tenant,
                actor=request.user,
                alert=alert,
                feedback=feedback,
                note=note,
            )
            messages.success(request, f"تم تقييم التنبيه #{alert.pk} بنجاح.")
        except ValidationError as exc:
            messages.error(request, "; ".join(exc.messages))
        return redirect("alerts:center")

    status_filter = request.GET.get("status", "open")
    qs = Alert.objects.for_tenant(request.tenant).select_related("truck", "reviewed_by")
    if status_filter in (Alert.Status.OPEN, Alert.Status.RESOLVED, Alert.Status.DISMISSED):
        qs = qs.filter(status=status_filter)

    return render(
        request,
        "alerts/action_center.html",
        {
            "active_nav": "alerts",
            "alerts": qs[:100],
            "status_filter": status_filter,
        },
    )
