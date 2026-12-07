---
paths:
  - "backend/apps/multi_tenancy/**"
  - "backend/apps/core/**"
  - "backend/middleware/**"
  - "backend/apps/rfid/**"
---

# Multi-tenancy

- Admin DB holds `ClientOrganization` / `ConnectionConfiguration`; each tenant has its own database.
- Request flow: `TenantMiddleware` → token `org_id` → `ClientOrganization` → `set_current_tenant_id` +
  `setup_tenant_database`. Tenant/company context is **thread-local** (`apps/core/company_context.py`).
- Anything outside the Django middleware stack (Celery, RFID async worker, MCP server) must set up and
  **clean up** the tenant context itself (`TenantConnectionManager.cleanup()`, `clear_current_tenant_id()`).
- Never leak context across requests/threads; always `finally`-clean.
- Gate-scan / multi-replica races: use the existing lock pattern, don't invent a new one.

<!-- TODO(Balaji): rules for creating tenant DBs (Terraform provisioning), caching of connection strings -->
