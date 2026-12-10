"""Authentication and owner-only user management views."""

from django.contrib import messages
from django.contrib.auth.views import LoginView, LogoutView
from django.core.exceptions import ValidationError
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from apps.accounts.forms import (
    ArabicAuthenticationForm,
    TenantUserCreateForm,
    TenantUserUpdateForm,
)
from apps.accounts.models import User, UserRole
from apps.accounts.services import (
    create_tenant_user,
    set_tenant_user_active,
    update_tenant_user,
)
from apps.core.permissions import require_roles


class ArabicLoginView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = ArabicAuthenticationForm
    redirect_authenticated_user = True


class ArabicLogoutView(LogoutView):
    http_method_names = ["post"]


@require_roles(UserRole.OWNER)
def user_management(request: HttpRequest) -> HttpResponse:
    """Owner-only view to list, create, or activate/deactivate team members."""
    form = TenantUserCreateForm()
    if request.method == "POST":
        action = request.POST.get("action", "create")
        if action == "toggle_active":
            target_id = request.POST.get("user_id")
            target = get_object_or_404(User, pk=target_id, company=request.tenant)
            try:
                set_tenant_user_active(
                    company=request.tenant,
                    actor=request.user,
                    target_user=target,
                    is_active=not target.is_active,
                )
                state_msg = "تفعيل" if target.is_active else "إيقاف"
                messages.success(request, f"تم {state_msg} حساب المستخدم: {target.username}")
            except ValidationError as exc:
                messages.error(request, "; ".join(exc.messages))
            return redirect("accounts:users")

        form = TenantUserCreateForm(request.POST)
        if form.is_valid():
            try:
                user = create_tenant_user(
                    company=request.tenant,
                    actor=request.user,
                    **form.cleaned_data,
                )
                messages.success(request, f"تم إنشاء حساب المستخدم: {user.username}")
                return redirect("accounts:users")
            except (ValidationError, Exception) as exc:
                msg = "; ".join(exc.messages) if hasattr(exc, "messages") else str(exc)
                messages.error(request, msg)

    users = User.objects.filter(company=request.tenant).order_by("role", "username")
    return render(
        request,
        "accounts/users_list.html",
        {
            "active_nav": "users",
            "users": users,
            "form": form,
        },
    )


@require_roles(UserRole.OWNER)
def user_detail(request: HttpRequest, user_id: int) -> HttpResponse:
    """Owner-only view to edit a team member's username, role, active state, or password."""
    target = get_object_or_404(User, pk=user_id, company=request.tenant)
    form = TenantUserUpdateForm(
        initial={
            "username": target.username,
            "full_name_ar": target.full_name_ar,
            "role": target.role,
            "is_active": target.is_active,
        }
    )

    if request.method == "POST":
        form = TenantUserUpdateForm(request.POST)
        if form.is_valid():
            try:
                update_tenant_user(
                    company=request.tenant,
                    actor=request.user,
                    target_user=target,
                    **form.cleaned_data,
                )
                messages.success(request, f"تم تحديث بيانات المستخدم: {target.username}")
                return redirect("accounts:users")
            except ValidationError as exc:
                messages.error(request, "; ".join(exc.messages))

    return render(
        request,
        "accounts/user_detail.html",
        {
            "active_nav": "users",
            "target_user": target,
            "form": form,
        },
    )
