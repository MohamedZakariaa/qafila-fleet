# 02 — البنية التحتية والإعدادات (Infrastructure & Config)

يغطي هذا الملف كل ملفات التشغيل، Docker، CI/CD، وإعدادات Django في `config/`.

---
## `manage.py`

**الشرح:** نقطة الدخول لسطر أوامر Django (`migrate`, `runserver`, `shell`). يضبط `DJANGO_SETTINGS_MODULE` افتراضياً على `config.settings.dev`.

```python
#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""

import os
import sys


def main() -> None:
    """Run administrative tasks."""
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
```

---
## `pyproject.toml`

**الشرح:** إعدادات `ruff` (قواعد الفحص والتنسيق بحد 100 حرف للسطر لبايثون 3.12+) وإعدادات `pytest` (`DJANGO_SETTINGS_MODULE = config.settings.test`).

```toml
[project]
name = "fleet-cost-intelligence"
version = "0.1.0"
requires-python = ">=3.12"

[tool.ruff]
target-version = "py312"
line-length = 100
exclude = ["*/migrations/*", ".venv", "staticfiles"]

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B", "DJ"]
ignore = ["DJ001"]

[tool.ruff.format]
quote-style = "double"
indent-style = "space"

[tool.pytest.ini_options]
DJANGO_SETTINGS_MODULE = "config.settings.test"
pythonpath = ["."]
testpaths = ["tests"]
python_files = ["test_*.py"]
addopts = "-ra -q --strict-markers"
```

---
## `requirements.txt`

**الشرح:** اعتماديات الإنتاج والتشغيل الأساسية: Django 5.1، psycopg لقاعدة PostgreSQL، django-storages[s3]، openpyxl لتصدير Excel، gunicorn، وwhitenoise.

```text
Django>=5.1,<5.2
psycopg[binary]>=3.2,<4.0
django-storages[s3]>=1.14,<2.0
openpyxl>=3.1,<4.0
gunicorn>=23.0,<24.0
whitenoise>=6.8,<7.0
```

---
## `requirements-dev.txt`

**الشرح:** اعتماديات التطوير والاختبار: يرث `requirements.txt` ويضيف `pytest` و`pytest-django` و`ruff`.

```text
-r requirements.txt
pytest>=8.3,<9.0
pytest-django>=4.9,<5.0
ruff>=0.8,<1.0
```

---
## `.env.example`

**الشرح:** قالب متغيرات البيئة المطلوبة للتشغيل (مفتاح Django السري، إعدادات PostgreSQL، المنطقة الزمنية، وإعدادات S3/R2).

```ini
# Django Core
DJANGO_SETTINGS_MODULE=config.settings.dev
DJANGO_SECRET_KEY=change-me-in-production-use-long-random-string
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1

# Database (PostgreSQL 16)
POSTGRES_DB=fleet_db
POSTGRES_USER=fleet_user
POSTGRES_PASSWORD=fleet_pass
POSTGRES_HOST=db
POSTGRES_PORT=5432

# Localization
TIME_ZONE=Asia/Riyadh

# Object Storage (django-storages S3/R2; False uses local filesystem in dev)
USE_S3_STORAGE=False
AWS_ACCESS_KEY_ID=
AWS_SECRET_ACCESS_KEY=
AWS_STORAGE_BUCKET_NAME=
AWS_S3_ENDPOINT_URL=
AWS_S3_REGION_NAME=auto
```

---
## `.gitignore`

**الشرح:** يستبعد البيئة الافتراضية `.venv/`، ملفات الكاش، قاعدة SQLite المحلية `db.sqlite3`، والملفات المرفوعة `media/` و`staticfiles/`.

```text
.venv/
__pycache__/
*.py[cod]
*$py.class
.env
db.sqlite3
staticfiles/
media/
.pytest_cache/
.ruff_cache/
.coverage
htmlcov/
```

---
## `Dockerfile`

**الشرح:** صورة Docker للإنتاج مبنية على `python:3.12-slim`، تثبّت الاعتماديات وتنشئ مستخدماً غير جذري (`django`) وتشغّل `gunicorn`.

```dockerfile
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN addgroup --system django && adduser --system --ingroup django django \
    && mkdir -p /app/staticfiles /app/media \
    && chown -R django:django /app

USER django

EXPOSE 8000

CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3"]
```

---
## `docker-compose.yml`

**الشرح:** تعريف خدمتي `db` (PostgreSQL 16 Alpine مع healthcheck) و`web` (تطبيق Django ينفذ التهجير ثم يشغل الخادم).

```yaml
services:
  db:
    image: postgres:16-alpine
    restart: unless-stopped
    environment:
      POSTGRES_DB: ${POSTGRES_DB:-fleet_db}
      POSTGRES_USER: ${POSTGRES_USER:-fleet_user}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-fleet_pass}
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER:-fleet_user} -d ${POSTGRES_DB:-fleet_db}"]
      interval: 5s
      timeout: 5s
      retries: 5

  web:
    build: .
    restart: unless-stopped
    env_file:
      - .env.example
    environment:
      POSTGRES_HOST: db
    ports:
      - "8000:8000"
    volumes:
      - .:/app
    depends_on:
      db:
        condition: service_healthy
    command: >
      sh -c "python manage.py migrate --noinput &&
             python manage.py runserver 0.0.0.0:8000"

volumes:
  postgres_data:
```

---
## `.github/workflows/ci.yml`

**الشرح:** سير عمل GitHub Actions: يشغّل PostgreSQL 16، ويفحص الكود بـ `ruff check` و`ruff format --check`، ثم يشغّل اختبارات `pytest`.

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  lint-and-test:
    runs-on: ubuntu-latest

    services:
      postgres:
        image: postgres:16-alpine
        env:
          POSTGRES_DB: fleet_test
          POSTGRES_USER: fleet_user
          POSTGRES_PASSWORD: fleet_pass
        ports:
          - 5432:5432
        options: >-
          --health-cmd pg_isready
          --health-interval 5s
          --health-timeout 5s
          --health-retries 5

    steps:
      - uses: actions/checkout@v4

      - name: Set up Python 3.12
        uses: actions/setup-python@v5
        with:
          python-version: "3.12"
          cache: "pip"

      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements-dev.txt

      - name: Ruff lint & format check
        run: |
          ruff check .
          ruff format --check .

      - name: Run pytest (Tenant Isolation, RBAC & Audit)
        env:
          DJANGO_SETTINGS_MODULE: config.settings.test
          POSTGRES_DB: fleet_test
          POSTGRES_USER: fleet_user
          POSTGRES_PASSWORD: fleet_pass
          POSTGRES_HOST: localhost
          POSTGRES_PORT: "5432"
        run: pytest
```

---
## `config/__init__.py`

**الشرح:** حزمة إعدادات المشروع الرئيسية.

```python
"""Fleet Cost Intelligence & Control Django project."""
```

---
## `config/settings/__init__.py`

**الشرح:** حزمة ملفات الإعدادات المقسمة (`base`, `dev`, `test`).

```python
"""Settings package."""
```

---
## `config/settings/base.py`

**الشرح:** الإعدادات المشتركة: التطبيقات المثبتة، `TenantMiddleware`، نموذج المستخدم `AUTH_USER_MODEL = 'accounts.User'`، معالج سياق اللغة `ui_language`، إعدادات PostgreSQL، وتخزين الملفات `S3`/`FileSystem`.

```python
"""Base Django settings for Fleet Cost Intelligence & Control."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent

SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "dev-insecure-secret-key-do-not-use-in-production",
)
DEBUG = os.environ.get("DJANGO_DEBUG", "False").lower() in ("true", "1", "yes")
ALLOWED_HOSTS = [
    h.strip()
    for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
    if h.strip()
]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Domain apps (Modular Monolith)
    "apps.core",
    "apps.tenants",
    "apps.accounts",
    "apps.audit",
    "apps.fleet",
    "apps.operations",
    "apps.maintenance",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "apps.tenants.middleware.TenantMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.core.context_processors.ui_language",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("POSTGRES_DB", "fleet_db"),
        "USER": os.environ.get("POSTGRES_USER", "fleet_user"),
        "PASSWORD": os.environ.get("POSTGRES_PASSWORD", "fleet_pass"),
        "HOST": os.environ.get("POSTGRES_HOST", "localhost"),
        "PORT": os.environ.get("POSTGRES_PORT", "5432"),
    }
}

AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "ar"
TIME_ZONE = os.environ.get("TIME_ZONE", "Asia/Riyadh")
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

USE_S3_STORAGE = os.environ.get("USE_S3_STORAGE", "False").lower() in ("true", "1", "yes")
if USE_S3_STORAGE:
    STORAGES = {
        "default": {
            "BACKEND": "storages.backends.s3.S3Storage",
            "OPTIONS": {
                "access_key": os.environ.get("AWS_ACCESS_KEY_ID"),
                "secret_key": os.environ.get("AWS_SECRET_ACCESS_KEY"),
                "bucket_name": os.environ.get("AWS_STORAGE_BUCKET_NAME"),
                "endpoint_url": os.environ.get("AWS_S3_ENDPOINT_URL") or None,
                "region_name": os.environ.get("AWS_S3_REGION_NAME", "auto"),
                "querystring_auth": True,
                "default_acl": "private",
            },
        },
        "staticfiles": {
            "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
        },
    }
else:
    STORAGES = {
        "default": {
            "BACKEND": "django.core.files.storage.FileSystemStorage",
        },
        "staticfiles": {
            "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
        },
    }

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "core:dashboard"
LOGOUT_REDIRECT_URL = "accounts:login"
```

---
## `config/settings/dev.py`

**الشرح:** إعدادات التطوير المحلي: يفعّل `DEBUG=True`، ويستخدم `db.sqlite3` تلقائياً عند عدم ضبط `POSTGRES_HOST` لسهولة التشغيل على ويندوز.

```python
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
```

---
## `config/settings/test.py`

**الشرح:** إعدادات الاختبار: يستخدم مُشفّر كلمات مرور سريع `MD5PasswordHasher` وSQLite في الذاكرة عند عدم ضبط `POSTGRES_HOST`.

```python
"""Test settings."""

import os

from .base import *  # noqa: F403

DEBUG = False
SECRET_KEY = "test-secret-key-not-for-production"
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

# Use PostgreSQL when POSTGRES_HOST is explicitly configured (e.g., CI / Docker),
# otherwise fall back to fast in-memory SQLite for local unit/integration runs.
if not os.environ.get("POSTGRES_HOST"):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": ":memory:",
        }
    }

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
```

---
## `config/urls.py`

**الشرح:** خريطة المسارات الرئيسية للمشروع: تربط مسارات `admin/` و`accounts/` و`audit/` و`fleet/` و`ops/` و`maintenance/` و`core`، وتخدم `MEDIA_URL` في وضع التطوير.

```python
"""Root URL configuration."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("apps.accounts.urls")),
    path("audit/", include("apps.audit.urls")),
    path("fleet/", include("apps.fleet.urls")),
    path("ops/", include("apps.operations.urls")),
    path("maintenance/", include("apps.maintenance.urls")),
    path("", include("apps.core.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
```

---
## `config/wsgi.py`

**الشرح:** نقطة دخول WSGI لتشغيل التطبيق في الإنتاج عبر `gunicorn`.

```python
"""WSGI config for Fleet Cost Intelligence & Control."""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

application = get_wsgi_application()
```

---
