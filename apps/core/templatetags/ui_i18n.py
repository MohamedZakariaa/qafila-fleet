"""Bilingual Arabic/English template tags & consistent date/number formatting."""

from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from django import template

register = template.Library()

_AR_MONTHS = (
    "",
    "يناير",
    "فبراير",
    "مارس",
    "أبريل",
    "مايو",
    "يونيو",
    "يوليو",
    "أغسطس",
    "سبتمبر",
    "أكتوبر",
    "نوفمبر",
    "ديسمبر",
)
_EN_MONTHS = (
    "",
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
)


@register.simple_tag(takes_context=True)
def bi(context: dict[str, object], ar_text: str, en_text: str) -> str:
    """Return English text when `ui_lang == 'en'`, otherwise Arabic text."""
    return en_text if context.get("ui_lang") == "en" else ar_text


@register.filter
def ar_date(value: date | datetime | None, lang: str = "ar") -> str:
    """Format a date unambiguously with month name (e.g. '10 ديسمبر 2026')."""
    if value is None:
        return "—"
    if isinstance(value, datetime):
        value = value.date()
    if lang == "en":
        return f"{value.day} {_EN_MONTHS[value.month]} {value.year}"
    return f"{value.day} {_AR_MONTHS[value.month]} {value.year}"


@register.filter
def fmt_dec(value: Decimal | float | int | str | None, places: int = 2) -> str:
    """Format decimal consistently with comma thousands and dot decimal (e.g. 5,000.00)."""
    if value is None or value == "":
        return "—"
    try:
        num = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return str(value)
    return f"{num:,.{places}f}"


@register.filter
def fmt_int(value: Decimal | float | int | str | None) -> str:
    """Format integer consistently with comma thousands (e.g. 5,000)."""
    if value is None or value == "":
        return "—"
    try:
        num = int(round(float(value)))
    except (ValueError, TypeError):
        return str(value)
    return f"{num:,}"


@register.filter
def css_pct(value: Decimal | float | int | None) -> str:
    """Format percentage as unlocalized dot-decimal float for inline CSS width."""
    if value is None:
        return "0"
    try:
        clamped = max(0.0, min(100.0, float(value)))
    except (ValueError, TypeError):
        return "0"
    return f"{clamped:.2f}"


_AUDIT_ACTIONS_AR: dict[str, str] = {
    "truck.created": "إضافة شاحنة",
    "truck.updated": "تعديل بيانات شاحنة",
    "truck.excel_imported": "استيراد شاحنات من إكسل",
    "driver.created": "إضافة سائق",
    "fuel_record.created": "تسجيل تفويلة وقود",
    "odometer_reading.created": "تسجيل قراءة عداد",
    "expense.created": "تسجيل مصروف",
    "revenue.created": "تسجيل إيراد",
    "fuel.approved": "اعتماد تفويلة وقود",
    "odo.approved": "اعتماد قراءة عداد",
    "exp.approved": "اعتماد مصروف",
    "rev.approved": "اعتماد إيراد",
    "fuel.reversed": "رفض / عكس تفويلة",
    "odo.reversed": "رفض / عكس قراءة عداد",
    "exp.reversed": "رفض / عكس مصروف",
    "rev.reversed": "رفض / عكس إيراد",
    "maintenance.logged": "تسجيل صيانة",
    "demo.loaded": "تشغيل بيانات تجريبية",
    "user.created": "إنشاء مستخدم",
    "company.settings_updated": "تحديث إعدادات الشركة",
}

_AUDIT_ENTITIES_AR: dict[str, str] = {
    "Truck": "شاحنة",
    "Driver": "سائق",
    "FuelRecord": "تفويلة وقود",
    "OdometerReading": "قراءة عداد",
    "Expense": "مصروف",
    "RevenueEntry": "إيراد",
    "MaintenanceRecord": "سجل صيانة",
    "Company": "الشركة",
    "User": "مستخدم",
}


@register.filter
def audit_action_label(action: str, lang: str = "ar") -> str:
    """Humanize AuditLog action codes into clear Arabic or English."""
    if lang == "en":
        return action.replace(".", " · ").replace("_", " ").title()
    return _AUDIT_ACTIONS_AR.get(action, action)


@register.filter
def audit_entity_label(entity_type: str, lang: str = "ar") -> str:
    """Humanize AuditLog entity_type into Arabic or English."""
    if lang == "en":
        return entity_type
    return _AUDIT_ENTITIES_AR.get(entity_type, entity_type)
