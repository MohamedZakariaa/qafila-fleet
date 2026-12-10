"""Template context processors for UI language (ar/en) and sync timestamp."""

from django.http import HttpRequest
from django.utils import timezone


def get_ui_lang(request: HttpRequest) -> str:
    """Resolve active UI language ('ar' or 'en') from session or cookie."""
    lang = None
    if hasattr(request, "session"):
        lang = request.session.get("ui_lang")
    if lang not in ("ar", "en"):
        lang = request.COOKIES.get("fl_lang")
    return "en" if lang == "en" else "ar"


def ui_language(request: HttpRequest) -> dict[str, str]:
    """Expose `ui_lang`, `ui_dir`, and `last_sync_time` to all templates."""
    lang = get_ui_lang(request)
    return {
        "ui_lang": lang,
        "ui_dir": "ltr" if lang == "en" else "rtl",
        "last_sync_time": timezone.localtime().strftime("%H:%M"),
    }
