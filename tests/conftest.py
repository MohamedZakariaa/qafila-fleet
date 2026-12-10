"""Shared pytest fixtures for multi-tenant and RBAC tests."""

import pytest

from apps.accounts.models import User, UserRole
from apps.accounts.services import create_tenant_user
from apps.tenants.models import Company
from apps.tenants.services import create_company


@pytest.fixture
def company_a(db: None) -> Company:
    return create_company(name="شركة النقل الأولى", slug="company-a")


@pytest.fixture
def company_b(db: None) -> Company:
    return create_company(name="شركة النقل الثانية", slug="company-b")


@pytest.fixture
def owner_a(company_a: Company) -> User:
    return create_tenant_user(
        company=company_a,
        username="owner_a",
        password="TestPassword123!",
        role=UserRole.OWNER,
        full_name_ar="مالك الشركة الأولى",
    )


@pytest.fixture
def reviewer_a(company_a: Company) -> User:
    return create_tenant_user(
        company=company_a,
        username="reviewer_a",
        password="TestPassword123!",
        role=UserRole.REVIEWER,
        full_name_ar="مراجع الشركة الأولى",
    )


@pytest.fixture
def data_entry_a(company_a: Company) -> User:
    return create_tenant_user(
        company=company_a,
        username="entry_a",
        password="TestPassword123!",
        role=UserRole.DATA_ENTRY,
        full_name_ar="مدخل بيانات الأولى",
    )


@pytest.fixture
def owner_b(company_b: Company) -> User:
    return create_tenant_user(
        company=company_b,
        username="owner_b",
        password="TestPassword123!",
        role=UserRole.OWNER,
        full_name_ar="مالك الشركة الثانية",
    )


@pytest.fixture
def reviewer_b(company_b: Company) -> User:
    return create_tenant_user(
        company=company_b,
        username="reviewer_b",
        password="TestPassword123!",
        role=UserRole.REVIEWER,
        full_name_ar="مراجع الشركة الثانية",
    )


@pytest.fixture
def data_entry_b(company_b: Company) -> User:
    return create_tenant_user(
        company=company_b,
        username="entry_b",
        password="TestPassword123!",
        role=UserRole.DATA_ENTRY,
        full_name_ar="مدخل بيانات الثانية",
    )
