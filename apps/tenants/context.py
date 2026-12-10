"""Request/task-scoped tenant context using contextvars."""

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from apps.tenants.models import Company

_current_tenant: ContextVar["Company | None"] = ContextVar("current_tenant", default=None)


def get_current_tenant() -> "Company | None":
    """Return the active tenant Company for the current execution context, or None."""
    return _current_tenant.get()


def set_current_tenant(company: "Company | None") -> None:
    """Bind the active tenant Company to the current execution context."""
    _current_tenant.set(company)


def clear_current_tenant() -> None:
    """Clear the active tenant from the current execution context."""
    _current_tenant.set(None)


@contextmanager
def tenant_context(company: "Company | None") -> Iterator[None]:
    """Temporarily bind a tenant Company inside a with-block (useful for jobs/tests)."""
    token = _current_tenant.set(company)
    try:
        yield
    finally:
        _current_tenant.reset(token)
