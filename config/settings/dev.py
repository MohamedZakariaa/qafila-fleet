"""Development settings."""

import os

from .base import *  # noqa: F403

DEBUG = True

# Use PostgreSQL when POSTGRES_HOST is set (Docker / local Postgres);
# otherwise default to local SQLite so dev commands work out of the box.
if not os.environ.get("POSTGRES_HOST") or os.environ.get("USE_SQLITE", "").lower() in (
    "true",
    "1",
    "yes",
):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",  # noqa: F405
        }
    }

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
