"""Service layer for running alert rules and tagging reviewer feedback."""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User, UserRole
from apps.alerts.models import Alert
from apps.alerts.rules import (
    check_fuel_over_tank,
    check_fuel_variance,
    check_large_expense_no_doc,
    check_stale_odometer,
)
from apps.audit.services import log_action
from apps.core.permissions import assert_user_role
from apps.tenants.models import Company


@transaction.atomic
def run_alerts_for_company(company: Company) -> int:
    """Execute all 4 V1 alert rules for `company` and persist new deduplicated Alerts."""
    candidates = (
        check_fuel_over_tank(company)
        + check_fuel_variance(company)
        + check_large_expense_no_doc(company)
        + check_stale_odometer(company)
    )
    existing_keys = set(Alert.objects.for_tenant(company).values_list("dedup_key", flat=True))
    created_count = 0
    for item in candidates:
        if item["dedup_key"] in existing_keys:
            continue
        Alert.unscoped_objects.create(
            company=company,
            rule=item["rule"],
            truck=item["truck"],
            severity=item["severity"],
            why=item["why"],
            data_json=item["data_json"],
            action_text=item["action_text"],
            exposure_amount=item["exposure_amount"],
            dedup_key=item["dedup_key"],
        )
        existing_keys.add(item["dedup_key"])
        created_count += 1
    return created_count


@transaction.atomic
def tag_alert_feedback(
    *,
    company: Company,
    actor: User,
    alert: Alert,
    feedback: str,
    note: str = "",
) -> Alert:
    """Tag an alert as true_positive / known_reason / false_positive (reviewer or owner only)."""
    assert_user_role(actor, [UserRole.REVIEWER, UserRole.OWNER], company=company)
    if alert.company_id != company.pk:
        raise ValueError("التنبيه لا ينتمي لنفس الشركة.")
    if feedback not in (
        Alert.Feedback.TRUE_POSITIVE,
        Alert.Feedback.KNOWN_REASON,
        Alert.Feedback.FALSE_POSITIVE,
    ):
        raise ValidationError("تقييم غير صالح للتنبيه.")

    old_feedback = alert.feedback
    old_status = alert.status
    alert.feedback = feedback
    alert.feedback_note = note.strip()
    alert.status = (
        Alert.Status.DISMISSED
        if feedback == Alert.Feedback.FALSE_POSITIVE
        else Alert.Status.RESOLVED
    )
    alert.reviewed_by = actor
    alert.reviewed_at = timezone.now()
    alert.save(
        update_fields=[
            "feedback",
            "feedback_note",
            "status",
            "reviewed_by",
            "reviewed_at",
            "updated_at",
        ]
    )

    log_action(
        company=company,
        actor=actor,
        action="alert.tagged",
        entity_type="Alert",
        entity_id=str(alert.pk),
        old_values={"feedback": old_feedback, "status": old_status},
        new_values={"feedback": alert.feedback, "status": alert.status},
        reason=note.strip() or f"تقييم التنبيه: {alert.get_feedback_display()}",
    )
    return alert
