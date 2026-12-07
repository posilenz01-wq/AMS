---
paths:
  - "Infrastructure/**"
  - ".gitlab-ci.yml"
  - "**/Dockerfile*"
  - "docker-compose*.yml"
---

# Infrastructure & CI/CD

- GitLab CI (`.gitlab-ci.yml`): per-service `build-*-{dev,uat,prod,onprem,dkb}` and `deploy-*` jobs; AKS on Azure.
- Env-var changes must be applied to **every** deploy target (dev/uat/prod/onprem/DKB) — see the env-var audit doc
  at repo root before touching IaC env vars.
- Secrets: GitLab → Key Vault sync (`sync-tp-secrets` step in deploy-dev/uat); never commit secrets.
- Document downloads: keep the storage redirect; fix CORS on storage, never stream via Django.
- Backend image also runs celery and the MCP server (different `command`).

<!-- TODO(Balaji): environment promotion rules, rollback process, Terraform conventions, MCP ingress/host -->
