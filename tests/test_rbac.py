"""RBAC permission boundary tests across data_entry, reviewer, and owner."""

import pytest
from django.core.exceptions import PermissionDenied
from django.test import Client
from django.urls import reverse

from apps.accounts.models import User, UserRole
from apps.accounts.services import create_tenant_user
from apps.core.permissions import assert_user_role
from apps.tenants.models import Company
from apps.tenants.services import update_company_settings


@pytest.mark.django_db
def test_unauthenticated_redirects_to_login(client: Client) -> None:
    for url_name in (
        "core:dashboard",
        "core:operations_home",
        "core:management_home",
        "audit:list",
    ):
        response = client.get(reverse(url_name))
        assert response.status_code == 302
        assert reverse("accounts:login") in response.url


@pytest.mark.django_db
def test_health_check_public(client: Client) -> None:
    response = client.get(reverse("core:health"))
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.django_db
def test_data_entry_rbac_boundaries(client: Client, company_a: Company, data_entry_a: User) -> None:
    client.force_login(data_entry_a)

    assert client.get(reverse("core:operations_home")).status_code == 200
    assert client.get(reverse("core:management_home")).status_code == 403
    assert client.get(reverse("audit:list")).status_code == 403

    dash_resp = client.get(reverse("core:dashboard"))
    assert dash_resp.status_code == 302
    assert dash_resp.url == reverse("core:operations_home")

    with pytest.raises(PermissionDenied):
        update_company_settings(
            company=company_a,
            actor=data_entry_a,
            settings_patch={"fuel_variance_pct": 20},
        )

    with pytest.raises(PermissionDenied):
        create_tenant_user(
            company=company_a,
            actor=data_entry_a,
            username="unauth_user",
            password="TestPassword123!",
            role=UserRole.DATA_ENTRY,
        )


@pytest.mark.django_db
def test_reviewer_rbac_boundaries(client: Client, company_a: Company, reviewer_a: User) -> None:
    client.force_login(reviewer_a)

    assert client.get(reverse("core:operations_home")).status_code == 200
    assert client.get(reverse("core:management_home")).status_code == 200
    assert client.get(reverse("operations:revenue")).status_code == 200
    assert client.get(reverse("operations:review")).status_code == 200
    assert client.get(reverse("audit:list")).status_code == 403

    dash_resp = client.get(reverse("core:dashboard"))
    assert dash_resp.status_code == 302
    assert dash_resp.url == reverse("core:management_home")

    with pytest.raises(PermissionDenied):
        update_company_settings(
            company=company_a,
            actor=reviewer_a,
            settings_patch={"fuel_variance_pct": 20},
        )


@pytest.mark.django_db
def test_owner_rbac_full_access_and_rtl_layout(
    client: Client, company_a: Company, owner_a: User
) -> None:
    client.force_login(owner_a)

    ops_resp = client.get(reverse("core:operations_home"))
    mgmt_resp = client.get(reverse("core:management_home"))
    audit_resp = client.get(reverse("audit:list"))

    assert ops_resp.status_code == 200
    assert mgmt_resp.status_code == 200
    assert audit_resp.status_code == 200

    dash_resp = client.get(reverse("core:dashboard"))
    assert dash_resp.status_code == 302
    assert dash_resp.url == reverse("core:management_home")

    html = mgmt_resp.content.decode("utf-8")
    assert '<html lang="ar" dir="rtl">' in html
    assert company_a.name in html


@pytest.mark.django_db
def test_assert_user_role_cross_tenant_guard(company_b: Company, owner_a: User) -> None:
    with pytest.raises(PermissionDenied):
        assert_user_role(owner_a, [UserRole.OWNER], company=company_b)


@pytest.mark.django_db
def test_language_toggle_switches_between_ar_and_en(client: Client, owner_a: User) -> None:
    client.force_login(owner_a)

    # Default is Arabic RTL
    resp_ar = client.get(reverse("core:management_home"))
    assert '<html lang="ar" dir="rtl">' in resp_ar.content.decode("utf-8")

    # Toggle to English LTR
    toggle_resp = client.post(
        reverse("core:toggle_language"),
        {"next": reverse("core:management_home")},
        follow=True,
    )
    html_en = toggle_resp.content.decode("utf-8")
    assert '<html lang="en" dir="ltr">' in html_en
    assert "Overview" in html_en

    # Toggle back to Arabic RTL
    toggle_back = client.post(
        reverse("core:toggle_language"),
        {"next": reverse("core:management_home")},
        follow=True,
    )
    assert '<html lang="ar" dir="rtl">' in toggle_back.content.decode("utf-8")


@pytest.mark.django_db
def test_user_management_owner_only(
    client: Client,
    company_a: Company,
    data_entry_a: User,
    reviewer_a: User,
    owner_a: User,
) -> None:
    url = reverse("accounts:users")
    client.force_login(data_entry_a)
    assert client.get(url).status_code == 403

    client.force_login(reviewer_a)
    assert client.get(url).status_code == 403

    client.force_login(owner_a)
    assert client.get(url).status_code == 200
    resp = client.post(
        url,
        {
            "username": "new_ops",
            "full_name_ar": "موظف جديد",
            "role": UserRole.DATA_ENTRY,
            "password": "Pass1234!",
        },
    )
    assert resp.status_code == 302
    created = User.objects.get(company=company_a, username="new_ops")

    # Owner edits username, promotes to reviewer, and resets password
    edit_url = reverse("accounts:user_detail", args=[created.pk])
    edit_resp = client.post(
        edit_url,
        {
            "username": "new_ops_v2",
            "full_name_ar": "موظف مراجع",
            "role": UserRole.REVIEWER,
            "password": "NewPassword99!",
            "is_active": "on",
        },
    )
    assert edit_resp.status_code == 302
    created.refresh_from_db()
    assert created.username == "new_ops_v2"
    assert created.role == UserRole.REVIEWER
    assert created.check_password("NewPassword99!") is True

    # Deactivate and reactivate user
    client.post(url, {"action": "toggle_active", "user_id": created.pk})
    created.refresh_from_db()
    assert created.is_active is False

    client.post(url, {"action": "toggle_active", "user_id": created.pk})
    created.refresh_from_db()
    assert created.is_active is True
