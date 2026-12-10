# Fleet Cost Intelligence & Control (مركز التحكم في أسطول النقل الثقيل)

تطبيق ويب B2B SaaS لإدارة وضبط تكاليف أساطيل النقل الثقيل (20–80 شاحنة)، مبني بهندسة **Modular Monolith** باستخدام **Python 3.12+ / Django 5.1 / PostgreSQL 16 / HTMX**.

---

## التشغيل السريع محلياً (بدون Docker)

```powershell
cd D:\fleet
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py runserver
```

افتح المتصفح على: `http://127.0.0.1:8000`

### حسابات التجربة المتاحة
| اسم المستخدم | كلمة المرور | الدور الوظيفي | الصلاحيات |
| :--- | :--- | :--- | :--- |
| `test` | `123` | `data_entry` (مدخل بيانات) | الشاحنات، تسجيل حركة، الصيانة |
| `admin` | `1234` | `owner` (مالك / مدير) | جميع الصفحات + نظرة عامة + المراجعة والاعتماد + سجل التدقيق |

## التشغيل عبر Docker Compose (PostgreSQL 16)

```powershell
cd D:\fleet
docker compose up --build
```

## الفحص والاختبارات (CI)

```powershell
cd D:\fleet
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\ruff.exe format --check .
.\.venv\Scripts\pytest.exe
```

---

## فهرس التوثيق الكامل (`docs/`)

1. [ARCHITECTURE_AND_SCOPE.md](docs/ARCHITECTURE_AND_SCOPE.md) — قواعد النطاق الصارمة (V1 Scope Guardrails) وخارطة الطريق.
2. [01_OVERVIEW_AND_ARCHITECTURE.md](docs/01_OVERVIEW_AND_ARCHITECTURE.md) — شرح المعمارية، العزل الأمني للمستأجرين، الصلاحيات، ودورة حياة البيانات.
3. [02_INFRA_AND_CONFIG.md](docs/02_INFRA_AND_CONFIG.md) — كود وشرح ملفات الإعدادات، Docker، CI/CD، و`config/`.
4. [03_APPS_CORE_TENANTS_ACCOUNTS_AUDIT.md](docs/03_APPS_CORE_TENANTS_ACCOUNTS_AUDIT.md) — كود وشرح تطبيقات النواة: `core`, `tenants`, `accounts`, `audit`.
5. [04_APPS_FLEET_OPERATIONS_MAINTENANCE.md](docs/04_APPS_FLEET_OPERATIONS_MAINTENANCE.md) — كود وشرح تطبيقات التشغيل: `fleet`, `operations`, `maintenance`.
6. [05_FRONTEND_TEMPLATES_AND_TESTS.md](docs/05_FRONTEND_TEMPLATES_AND_TESTS.md) — كود وشرح الواجهات (`templates/`, `static/`) والاختبارات (`tests/`).
