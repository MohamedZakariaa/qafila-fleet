"""Service layer for tenant user creation and RBAC management."""

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction

from apps.accounts.models import User, UserRole
from apps.audit.services import log_action
from apps.tenants.models import Company


@transaction.atomic
def create_tenant_user(
    *,
    company: Company,
    username: str,
    password: str,
    role: str = UserRole.DATA_ENTRY,
    full_name_ar: str = "",
    email: str = "",
    actor: User | None = None,
) -> User:
    """
    Create a user bound to `company`.

    When `actor` is provided, only an `owner` of the same company may create users.
    `actor=None` is reserved for initial system/CLI provisioning.
    """
    if actor is not None:
        if actor.company_id != company.pk or actor.role != UserRole.OWNER:
            raise PermissionDenied("فقط مالك الشركة يمكنه إضافة مستخدمين للشركة.")

    if role not in UserRole.values:
        raise ValidationError(f"دور وظيفي غير صالح: {role}")

    user = User.objects.create_user(
        username=username,
        password=password,
        email=email,
        company=company,
        role=role,
        full_name_ar=full_name_ar,
    )

    log_action(
        company=company,
        actor=actor,
        action="user.created",
        entity_type="User",
        entity_id=str(user.pk),
        old_values={},
        new_values={
            "username": user.username,
            "role": user.role,
            "full_name_ar": user.full_name_ar,
        },
        reason="إنشاء حساب مستخدم جديد",
    )
    return user


@transaction.atomic
def update_tenant_user(
    *,
    company: Company,
    actor: User,
    target_user: User,
    username: str,
    role: str,
    full_name_ar: str = "",
    password: str = "",
    is_active: bool = True,
) -> User:
    """Update a team member's username, role, name, active status, or password (owner only)."""
    if actor.company_id != company.pk or actor.role != UserRole.OWNER:
        raise PermissionDenied("فقط مالك الشركة يمكنه تعديل بيانات المستخدمين.")
    if target_user.company_id != company.pk:
        raise PermissionDenied("غير مسموح بتعديل مستخدم من شركة أخرى.")
    if role not in UserRole.values:
        raise ValidationError(f"دور وظيفي غير صالح: {role}")

    if target_user.pk == actor.pk and (not is_active or role != UserRole.OWNER):
        raise ValidationError("لا يمكنك تعطيل حسابك أو سحب صلاحية المالك من نفسك.")

    clean_username = username.strip()
    if User.objects.filter(username=clean_username).exclude(pk=target_user.pk).exists():
        raise ValidationError("اسم المستخدم مستخدم بالفعل.")

    old_values = {
        "username": target_user.username,
        "role": target_user.role,
        "full_name_ar": target_user.full_name_ar,
        "is_active": target_user.is_active,
    }

    target_user.username = clean_username
    target_user.role = role
    target_user.full_name_ar = full_name_ar.strip()
    target_user.is_active = is_active
    if password:
        target_user.set_password(password)
    target_user.save()

    new_values = {
        "username": target_user.username,
        "role": target_user.role,
        "full_name_ar": target_user.full_name_ar,
        "is_active": target_user.is_active,
        "password_changed": bool(password),
    }
    log_action(
        company=company,
        actor=actor,
        action="user.updated",
        entity_type="User",
        entity_id=str(target_user.pk),
        old_values=old_values,
        new_values=new_values,
        reason=f"تحديث حساب المستخدم {target_user.username}",
    )
    return target_user


@transaction.atomic
def set_tenant_user_active(
    *,
    company: Company,
    actor: User,
    target_user: User,
    is_active: bool,
) -> User:
    """Activate or deactivate a team member (owner only, preserves audit history)."""
    return update_tenant_user(
        company=company,
        actor=actor,
        target_user=target_user,
        username=target_user.username,
        role=target_user.role,
        full_name_ar=target_user.full_name_ar,
        is_active=is_active,
    )
