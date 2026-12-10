# Fleet Cost Intelligence & Control (قافلة — مركز تحكم الأسطول)

تطبيق ويب B2B SaaS لإدارة وضبط تكاليف أساطيل النقل الثقيل (20–80 شاحنة)، مبني بهندسة **Modular Monolith** باستخدام **Python 3.12+ / Django 5.1 / PostgreSQL 16 / HTMX**.

---

## التشغيل السريع محلياً (وضع التطوير)

```powershell
cd D:\fleet
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py runserver
```

افتح المتصفح على: `http://127.0.0.1:8000`

> **ملاحظة أمنية:** أنشئ حساب المالك الأول محلياً عبر `manage.py createsuperuser` أو `create_company` / `create_tenant_user`، ولا تستخدم كلمات مرور افتراضية في أي بيئة حية.

## التشغيل عبر Docker Compose (PostgreSQL 16)

```powershell
cd D:\fleet
docker compose up --build
```

## مهام Cron اليومية والنسخ الاحتياطي

```powershell
# تشغيل محرك قواعد التنبيهات اليومي
.\.venv\Scripts\python.exe manage.py run_alert_rules

# أخذ نسخة احتياطية واستعادتها
.\.venv\Scripts\python.exe manage.py backup_db
.\.venv\Scripts\python.exe manage.py restore_db backups\<filename>
```

## الإنتاج (Production Hardening)

اضبط `DJANGO_SETTINGS_MODULE=config.settings.prod` ووفّر `DJANGO_SECRET_KEY` قوياً في متغيرات البيئة لتفعيل `SECURE_SSL_REDIRECT` و`HSTS` وملفات تعريف الارتباط الآمنة تلقائياً.

## الفحص والاختبارات (CI)

```powershell
cd D:\fleet
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\ruff.exe format --check .
.\.venv\Scripts\pytest.exe
```

---

## فهرس التوثيق (`docs/`)

1. [ARCHITECTURE_AND_SCOPE.md](docs/ARCHITECTURE_AND_SCOPE.md) — قواعد النطاق الصارمة (V1 Scope Guardrails) وخارطة الطريق.
2. [01_OVERVIEW_AND_ARCHITECTURE.md](docs/01_OVERVIEW_AND_ARCHITECTURE.md) — شرح المعمارية، العزل الأمني للمستأجرين، الصلاحيات، ودورة حياة البيانات.
3. [02_INFRA_AND_CONFIG.md](docs/02_INFRA_AND_CONFIG.md) — البنية التحتية والإعدادات.
4. [03_APPS_CORE_TENANTS_ACCOUNTS_AUDIT.md](docs/03_APPS_CORE_TENANTS_ACCOUNTS_AUDIT.md) — تطبيقات النواة: `core`, `tenants`, `accounts`, `audit`.
5. [04_APPS_FLEET_OPERATIONS_MAINTENANCE.md](docs/04_APPS_FLEET_OPERATIONS_MAINTENANCE.md) — تطبيقات التشغيل: `fleet`, `operations`, `maintenance`.
6. [05_FRONTEND_TEMPLATES_AND_TESTS.md](docs/05_FRONTEND_TEMPLATES_AND_TESTS.md) — الواجهات والاختبارات.
