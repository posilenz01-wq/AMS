---
paths:
  - "backend/middleware/**"
  - "backend/apps/users/**"
  - "backend/apps/core/infrastructure/providers/auth/**"
  - "backend/apps/mcp_server/**"
---

# Authentication & security

- `INFRA_PROVIDER` (default `azure`): `azure` → **Auth0** (`middleware/auth0.py`), `onpremise` → **Authentik**
  (`middleware/authentik.py`). Swapped once in `settings/base.py`; don't add per-view provider branches.
- Three token kinds hit the API: Auth0 RS256, Authentik OIDC RS256, and our own HS256 "extended" token
  (signed with `SECRET_KEY`). HS256 tokens must **never** be accepted by any new external-facing surface.
- Tenant users are matched by `auth0_user_id` + `company__organization_id` + `is_active`; `org_id` claim → company.
- Never log tokens or secrets; secrets come from env / vault (Azure Key Vault, HashiCorp on-prem).
- Validate input on both ends; verify authentication before sensitive operations.

<!-- TODO(Balaji): password/invite policy, CORS/CSP rules, secret rotation process -->
