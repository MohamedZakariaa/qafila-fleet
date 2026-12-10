# 01 — النظرة العامة والمعمارية (Overview & Architecture)

## 1. النمط المعماري (Modular Monolith)
المشروع مبني كـ **Modular Monolith** بـ Django 5.1 حيث ينفصل كل نطاق عمل (`Domain`) في تطبيق مستقل تحت `apps/`:
- `apps.core`: النماذج المجردة المشتركة، حراس الصلاحيات (`RBAC`)، محرك تصدير Excel، تعدد اللغات (`ar`/`en`)، ولوحات القيادة.
- `apps.tenants`: نموذج الشركة (`Company`)، إعدادات العتبات، سياق المستأجر (`contextvars`)، `TenantMiddleware`، ومدير الاستعلام المعزول (`TenantScopedManager`).
- `apps.accounts`: نموذج المستخدم المخصص (`User`) بأدوار `data_entry` / `reviewer` / `owner`، وتسجيل الدخول والخروج.
- `apps.audit`: سجل التدقيق غير القابل للتعديل أو الحذف (`AuditLog`) وخدمة `log_action()`.
- `apps.fleet`: الشاحنات (`Truck`) والسائقون (`Driver`).
- `apps.operations`: الحركات التشغيلية والمالية (`FuelRecord`, `OdometerReading`, `Expense`) وسير عمل الاعتماد والعكس (`draft -> approved -> reversed`).
- `apps.maintenance`: سجلات الصيانة الدورية (`MaintenanceRecord`) وتحديث موعد الصيانة القادم.

> **قاعدة طبقة الكتابة (Write Layer):** جميع عمليات الإنشاء والتعديل والاعتماد والعكس تمر حصراً عبر دوال `services.py` داخل كل تطبيق وليس عبر الـ Views أو الـ Forms مباشرة.

---

## 2. دورة حياة الطلب والعزل الأمني (Multi-Tenancy Flow)

```mermaid
flowchart LR
    Req["HTTP Request"] --> Auth["AuthenticationMiddleware"]
    Auth --> TM["TenantMiddleware"]
    TM -->|"user.is_authenticated"| Ctx["set_current_tenant(user.company)"]
    Ctx --> View["View (@require_roles)"]
    View --> Svc["Service Layer (assert_user_role)"]
    Svc --> ORM["TenantScopedManager (company_id = tenant)"]
    ORM --> Audit["log_action() -> AuditLog"]
    Audit --> Resp["HTTP Response"]
    Resp --> Clear["finally: clear_current_tenant()"]
```

### لماذا هذا التصميم آمن؟
1. **Fail-Closed Manager:** استدعاء `Model.objects.all()` خارج سياق شركة نشطة يرجع QuerySet فارغاً (`.none()`).
2. **Cross-Tenant Guard:** استدعاء `Model.objects.for_tenant(other_company)` أثناء وجود مستأجر نشط مختلف يرفع `PermissionDenied`.
3. **Cleanup:** `TenantMiddleware` يمسح `ContextVar` في كتلة `finally` بعد انتهاء كل طلب لمنع أي تسرب بين الطلبات.

---

## 3. مصفوفة الصلاحيات (RBAC)

| الصلاحية / الصفحة | `data_entry` (مدخل بيانات) | `reviewer` (مراجع / محاسب) | `owner` (مالك / مدير) |
| :--- | :---: | :---: | :---: |
| الشاحنات (`/fleet/`) + التصدير | ✅ | ✅ | ✅ |
| تسجيل حركة (`/operations/`) | ✅ | ✅ | ✅ |
| الصيانة (`/maintenance/`) + التصدير | ✅ | ✅ | ✅ |
| المراجعة والاعتماد (`/ops/review/`) + التصدير | ❌ (`403`) | ✅ | ✅ |
| نظرة عامة (`/management/`) + التصدير | ❌ (`403`) | ❌ (`403`) | ✅ |
| سجل التدقيق (`/audit/`) + التصدير | ❌ (`403`) | ❌ (`403`) | ✅ |
| تعديل إعدادات الشركة / إضافة مستخدمين | ❌ | ❌ | ✅ |

---

## 4. مخطط قاعدة البيانات (ERD)

```mermaid
erDiagram
    Company ||--o{ User : has
    Company ||--o{ Driver : employs
    Company ||--o{ Truck : owns
    Driver ||--o{ Truck : drives
    Truck ||--o{ FuelRecord : logs
    Truck ||--o{ OdometerReading : logs
    Truck ||--o{ Expense : incurs
    Truck ||--o{ MaintenanceRecord : services
    Company ||--o{ AuditLog : records
```

---

## 5. عدم القابلية للحذف والتعديل (Append-Only & Immutability)
- **`AppendOnlyEventModel`:** يرث منه كل من `FuelRecord` و`OdometerReading` و`Expense` و`MaintenanceRecord`. يمنع دالة `delete()` تماماً ويرفع `ValidationError`.
- **`AuditLog`:** يمنع التعديل (`save()` على سجل موجود يرفع `ValidationError`)، ويمنع الحذف (`delete()` يرفع `ValidationError`)، كما يمنع `update()` و`delete()` على مستوى `QuerySet` عبر `ImmutableAuditQuerySet`.
