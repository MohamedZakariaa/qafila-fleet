"""Arabic-localized authentication forms."""

from django import forms
from django.contrib.auth.forms import AuthenticationForm

from apps.accounts.models import UserRole


class TenantUserCreateForm(forms.Form):
    """Owner-only form to add a new team member to the current company."""

    username = forms.CharField(label="اسم المستخدم", max_length=150)
    full_name_ar = forms.CharField(label="الاسم الكامل", max_length=150, required=False)
    role = forms.ChoiceField(label="الدور الوظيفي", choices=UserRole.choices)
    password = forms.CharField(
        label="كلمة المرور",
        widget=forms.PasswordInput(),
        min_length=3,
    )


class TenantUserUpdateForm(forms.Form):
    """Owner-only form to edit username, role, active state, or reset password."""

    username = forms.CharField(label="اسم المستخدم", max_length=150)
    full_name_ar = forms.CharField(label="الاسم الكامل", max_length=150, required=False)
    role = forms.ChoiceField(label="الدور الوظيفي", choices=UserRole.choices)
    password = forms.CharField(
        label="كلمة مرور جديدة (اتركه فارغاً للإبقاء على الحالية)",
        widget=forms.PasswordInput(),
        min_length=3,
        required=False,
    )
    is_active = forms.BooleanField(label="الحساب نشط (مسموح بالدخول)", required=False)


class ArabicAuthenticationForm(AuthenticationForm):
    """Authentication form with Arabic labels and RTL-friendly attributes."""

    username = forms.CharField(
        label="اسم المستخدم",
        widget=forms.TextInput(
            attrs={
                "autofocus": True,
                "class": "form-input",
                "placeholder": "أدخل اسم المستخدم",
                "autocomplete": "username",
            }
        ),
    )
    password = forms.CharField(
        label="كلمة المرور",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "class": "form-input",
                "placeholder": "أدخل كلمة المرور",
                "autocomplete": "current-password",
            }
        ),
    )

    error_messages = {
        "invalid_login": "اسم المستخدم أو كلمة المرور غير صحيحة. يرجى التأكد والمحاولة مرة أخرى.",
        "inactive": "هذا الحساب غير نشط. تواصل مع مدير النظام.",
    }
