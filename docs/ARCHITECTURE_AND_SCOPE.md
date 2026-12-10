# Fleet Cost Intelligence & Control — Architecture & Scope Rules (V1)

> **Status:** Persistent Architectural Contract & Scope Guardrails  
> **Target Audience:** Heavy-truck fleet owners (20–80 trucks) who lease trucks to companies and bear all operating costs.  
> **Primary Language (UI/UX):** Arabic (`<html lang="ar" dir="rtl">`) using logical CSS properties.

---

## 1. Product Vision & Non-Negotiable V1 Scope

**V1 Goal:** Prove daily cost-leak detection and prevent missed preventive maintenance (replacing Excel + WhatsApp manual tracking). This is a daily event-based cost control and early-warning system—**not** live GPS tracking.

### Strict Out-of-Scope (DO NOT BUILD OR SCAFFOLD in V1)
- ❌ GPS / telematics / live tracking
- ❌ Contract pricing engine (fixed/km/trip/mixed) — *V2*
- ❌ Invoicing, collections, or general accounting — *V3*
- ❌ WhatsApp API integration or OCR — *V3*
- ❌ Tire serial-number or axle-position tracking (tires are logged as simple `Expense` records with quantity, amount, and odometer)
- ❌ Spare parts warehouse / inventory
- ❌ Numeric Health Score or cross-company peer benchmarks
- ❌ Public API, Webhooks, or direct Power BI DB exposure (CSV export only in V1)
- ❌ React / Vue / Next.js SPA, Microservices, Celery / Redis, or Offline-first sync

---

## 2. Tech Stack & Architectural Constraints

| Layer | Choice | Notes |
|---|---|---|
| **Architecture** | Modular Monolith | Clean Django apps separated by domain |
| **Backend** | Python 3.12+, Django 5.x | Explicit `services.py` write layer per domain app |
| **Database** | PostgreSQL 16 | Indexed `tenant_id` (`company_id`) on all tenant-owned entities |
| **Frontend (V1)** | Django Templates + HTMX + Clean CSS | Arabic RTL (`dir="rtl"`), logical CSS (`margin-inline`, `padding-inline`, `text-align: start`), static HTMX (no Node/JS build pipeline) |
| **UX Views** | Operations View & Management View | Operations: desktop-first, keyboard-friendly office entry. Management: mobile-responsive Action Center & summary |
| **Background Jobs** | Django Management Commands | Executed via system Cron (NO Celery/Redis) |
| **File Storage** | `django-storages` | Local filesystem in dev; S3/R2-compatible Object Storage with signed URLs in prod |
| **Containerization & CI** | Docker Compose + GitHub Actions | `ruff` (lint/format) + `pytest` (including mandatory tenant isolation tests) |

---

## 3. Multi-Tenancy, RBAC & Data Integrity Rules

### 3.1 Strict Multi-Tenancy
- Every business entity belongs to a `tenants.Company` (`company` / `company_id` FK, indexed).
- Centralized tenant-scoped queryset/manager (`TenantScopedModel`, `TenantScopedManager`) and middleware (`TenantMiddleware`) ensure no view, service, admin action, or export can leak cross-tenant data.
- **Mandatory Automated Tenant Isolation Tests:** Every slice MUST include `pytest` tests proving Tenant A cannot read, list, update, approve, reverse, or export Tenant B's records (ORM queries, HTTP endpoints, and exports).

### 3.2 Role-Based Access Control (RBAC)
Three strict roles defined on `accounts.User`:
1. **`data_entry` (مدخل بيانات):**
   - Can create records and edit `draft` records only.
   - CANNOT approve, reverse, edit after approval, or view company-wide margin reports.
2. **`reviewer` (مراجع / محاسب):**
   - Can approve/reject records with a mandatory reason, create reversal/adjustment entries for approved records, review exceptions, and tag alerts (`true_positive` / `false_positive` / `known_reason`).
3. **`owner` (مالك / مدير):**
   - Full access to Management View, Action Center, Audit Log, large-expense approvals, CSV exports, tenant settings, and user management.

### 3.3 Append-Only Financial/Operational Events (NO Hard Deletes)
- Status lifecycle: `draft -> approved -> reversed` (with an explicit linked reversal/adjustment event).
- No hard deletes enforced at both model level and service layer.
- Provenance fields on every event model: `source` (`manual`, `whatsapp`, `excel_import`), `original_payload` (JSON snapshot before revision), `created_by`, `created_at`, `reviewed_by`, `reviewed_at`.
- Immutable `audit.AuditLog` recording who changed what, when, old/new values, and reason. Updating or deleting an `AuditLog` record is blocked at both model and manager/queryset levels.

### 3.4 Configuration Over Customization
- All client-varying parameters (alert thresholds, maintenance intervals, large-expense approval limits, missing-data day thresholds) live in per-tenant `Company.settings` JSON with documented defaults—never hardcoded in business logic.

### 3.5 Future-Proof Data Model Rules (for Upcoming Slices)
- `Revenue` will be a simple event table (`company`, `truck`, `period_month`, `amount`, `source: manual|computed`) so V2 contract calculations can write into it without schema rewrites.
- NEVER store `contract_vehicle_id` inside `Expense`.
- Never display truck profitability without explicit data-completeness warnings and labeling as cash-basis operational margin (excluding depreciation and tax).

---

## 4. Directory Structure & Domain Apps (Slice 1)

```text
fleet-cost-intelligence/
├── .github/
│   └── workflows/
│       └── ci.yml                 # ruff check/format + pytest against Postgres
├── docs/
│   └── ARCHITECTURE_AND_SCOPE.md  # This file
├── config/                        # Django project configuration
│   ├── __init__.py
│   ├── settings/
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── dev.py
│   │   └── test.py
│   ├── urls.py
│   └── wsgi.py
├── apps/
│   ├── core/                      # Shared abstract models, mixins, permissions, health, dashboard shells
│   ├── tenants/                   # Company model, settings defaults, TenantMiddleware, tenant context
│   ├── accounts/                  # Custom User model, RBAC roles, auth views, user services
│   └── audit/                     # Immutable AuditLog model & log_action() service
├── static/
│   ├── css/
│   │   └── app.css                # Clean RTL logical-property CSS
│   └── js/
│       └── htmx.min.js            # Local static HTMX (no CDN dependency, no JS build pipeline)
├── templates/
│   ├── base.html                  # Arabic RTL layout shell (Operations & Management nav)
│   ├── accounts/
│   │   └── login.html
│   └── core/
│       ├── operations_home.html   # Operations View shell
│       └── management_home.html   # Management View shell
├── tests/                         # Cross-app integration, tenant isolation, RBAC, and audit tests
├── .env.example
├── Dockerfile
├── docker-compose.yml
├── manage.py
├── pyproject.toml                 # ruff, pytest, dependencies
└── requirements.txt
```

---

## 5. Planned Vertical Slices Roadmap

- **Slice 1 (Current):** Project foundation, Docker Compose, CI, `Company` + `User` (RBAC), tenant scoping & middleware, Arabic RTL base layout + Operations/Management shells, immutable `AuditLog`, Tenant Isolation + RBAC test suite.
- **Slice 2:** `Truck` & `Driver` models + Excel import service.
- **Slice 3:** `OdometerReading`, `FuelRecord`, `Expense`, attachments, `draft -> approved` workflow.
- **Slice 4:** Full `AuditLog` integration, reversal/adjustment workflow, strict RBAC enforcement tests.
- **Slice 5:** Configurable Alert Rules Engine + `Action Center` + Reviewer feedback tagging.
- **Slice 6:** Preventive `MaintenancePlan` & `MaintenanceRecord`, Data Quality report, manual monthly `Revenue` & preliminary cash-basis margin.
- **Slice 7:** Daily owner summary report, tenant-isolated CSV exports, backup/restore scripts, production hardening.
