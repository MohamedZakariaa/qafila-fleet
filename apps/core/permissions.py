"""RBAC and tenant permission helpers for views and services."""

from collections.abc import Callable
from functools import wraps
from typing import TYPE_CHECKING, Any

from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.http import HttpRequest, HttpResponse

if TYPE_CHECKING:
    from apps.accounts.models import User
    from apps.tenants.models import Company


def assert_user_role(
    user: "User",
    allowed_roles: tuple[str, ...] | list[str],
    company: "Company | None" = None,
) -> None:
    """Service-layer guard verifying user authentication, tenant membership, and RBAC role."""
    if not user or not user.is_authenticated:
        raise PermissionDenied("يجب تسجيل الدخول أولاً.")
    if user.company_id is None:
        raise PermissionDenied("المستخدم غير مرتبط بأي شركة.")
    if company is not None and user.company_id != company.pk:
        raise PermissionDenied("غير مسموح بالوصول إلى بيانات شركة أخرى.")
    if user.role not in allowed_roles:
        raise PermissionDenied("ليست لديك الصلاحية اللازمة لتنفيذ هذا الإجراء.")


def require_roles(
    *allowed_roles: str,
) -> Callable[[Callable[..., Any]], Callable[..., HttpResponse]]:
    """View decorator enforcing authentication, active tenant, and RBAC role."""

    def decorator(view_func: Callable[..., Any]) -> Callable[..., HttpResponse]:
        @wraps(view_func)
        def _wrapped(request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            if getattr(request, "tenant", None) is None or request.user.company_id is None:
                raise PermissionDenied("الحساب غير مرتبط بشركة نشطة.")
            if request.user.role not in allowed_roles:
                raise PermissionDenied("ليست لديك الصلاحية اللازمة لعرض هذه الصفحة.")
            return view_func(request, *args, **kwargs)

        return _wrapped

    return decorator
