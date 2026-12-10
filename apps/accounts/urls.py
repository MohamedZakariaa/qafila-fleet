"""Accounts URL routing."""

from django.urls import path

from apps.accounts.views import (
    ArabicLoginView,
    ArabicLogoutView,
    user_detail,
    user_management,
)

app_name = "accounts"

urlpatterns = [
    path("login/", ArabicLoginView.as_view(), name="login"),
    path("logout/", ArabicLogoutView.as_view(), name="logout"),
    path("users/", user_management, name="users"),
    path("users/<int:user_id>/", user_detail, name="user_detail"),
]
