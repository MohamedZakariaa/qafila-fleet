"""Middleware to bind the authenticated user's Company to the request & context."""

from collections.abc import Callable

from django.core.exceptions import PermissionDenied
from django.http import HttpRequest, HttpResponse

from apps.tenants.context import clear_current_tenant, set_current_tenant


class TenantMiddleware:
    """Resolve request.tenant from authenticated user and isolate contextvars per request."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        clear_current_tenant()
        request.tenant = None

        user = getattr(request, "user", None)
        if user is not None and user.is_authenticated:
            company = getattr(user, "company", None)
            if company is not None:
                if not company.is_active:
                    raise PermissionDenied("حساب الشركة غير نشط حالياً.")
                request.tenant = company
                set_current_tenant(company)

        try:
            return self.get_response(request)
        finally:
            clear_current_tenant()
