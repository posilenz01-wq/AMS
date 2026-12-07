# General (always loaded)

Multi-tenant Asset Management System: Django backend, 2 React frontends (user/admin),
RFID edge app + middleware, MCP server. Azure/AKS cloud (Auth0), on-prem (Authentik), DKB variant.

- Address the user as "Balaji".
- DRY: look for an existing util/service/pattern before writing a new one.
- **Never run `makemigrations` / `ams_makemigrations`** — Balaji generates migrations manually.
  If a model change needs one, say so in the summary instead.
- Client source/credentials/personal data must not be pasted into chat (org policy). Use placeholders.
- Architecture, security-posture and compliance sign-off for client systems is a human decision — flag, don't decide.
- Summaries: structure as **Existing / New changes / Changes required / Suggested**.
- Commits only when asked. Default branch is `main`; branch first.

<!-- TODO(Balaji): branch naming, MR template, who reviews what -->
