---
paths:
  - "backend/**/*.py"
---

# Backend (Django 4.2 / DRF)

- Settings: `settings/base.py` shared; `development.py`, `production.py`, `test.py`. Env-driven via `os.environ`.
- Tenant-specific models: UUID pk, `company` FK, `CompanyManager()` as default manager, `simple_history` for audit.
  Add the app to `TENANT_SPECIFIC_APPS`.
- Use `transaction` from `apps.multi_tenancy`, **not** `django.db.transaction`.
- Logging: `logger = logging.getLogger(__name__)`.
- Keep inline imports of services where they exist to avoid circular imports.
- Uploads go through `handle_documents_from_request()` and `FileUploadMiddleware` trusted endpoints.
- Avoid N+1: `select_related` / `prefetch_related`; paginate list endpoints (`StandardResultsSetPagination`).
- Views: DRF viewsets + existing permission classes (`HasAssetPermission`) and filter backends
  (`CompanyFilterBackend`, `RoleLocationAccessFilterBackend`).
- Do not run `makemigrations` (see general.md).
- Deprecated: `UserGroup`/`ActivityType` `is_active` is removed from code but kept in DB; `is_deleted` is the source of truth.

<!-- TODO(Balaji): serializer/mixin conventions, error-response shape, API versioning policy -->
