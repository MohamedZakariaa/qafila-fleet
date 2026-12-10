"""Authentication and owner-only user management views."""

from django.contrib import messages
from django.contrib.auth.views import LoginView, LogoutView
from django.core.cache import cache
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

_MAX_LOGIN_ATTEMPTS = 5
_LOCKOUT_SECONDS = 15 * 60


class ArabicLoginView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = ArabicAuthenticationForm
    redirect_authenticated_user = True

    def _lock_key(self, request: HttpRequest) -> str:
        ip = request.META.get("REMOTE_ADDR", "unknown")
        uname = request.POST.get("username", "").strip().lower()
        return f"login_fail:{ip}:{uname}"

    def post(self, request: HttpRequest, *args: object, **kwargs: object) -> HttpResponse:
        key = self._lock_key(request)
        if cache.get(key, 0) >= _MAX_LOGIN_ATTEMPTS:
            form = self.get_form()
            form.add_error(
                None,
                "تم تجاوز عدد محاولات الدخول الفاشلة. يرجى المحاولة بعد 15 دقيقة.",
            )
            return self.form_invalid(form)
        return super().post(request, *args, **kwargs)

    def form_valid(self, form: ArabicAuthenticationForm) -> HttpResponse:
        cache.delete(self._lock_key(self.request))
        return super().form_valid(form)

    def form_invalid(self, form: ArabicAuthenticationForm) -> HttpResponse:
        key = self._lock_key(self.request)
        attempts = cache.get(key, 0) + 1
        cache.set(key, attempts, timeout=_LOCKOUT_SECONDS)
        return super().form_invalid(form)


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
