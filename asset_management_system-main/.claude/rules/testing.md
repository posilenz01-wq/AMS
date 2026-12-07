---
paths:
  - "backend/**/tests/**"
  - "backend/**/test_*.py"
  - "backend/conftest.py"
  - "frontend/**/*.test.*"
---

# Testing

- Backend: `pytest` (config in `backend/pytest.ini` and root `pyproject.toml`; `--no-migrations --reuse-db`,
  markers `slow`, `integration`, `unit`). Tests live in `apps/<app>/tests/`.
- Known env gap: tests that create tenant-scoped models (e.g. `Company`) in `setUp()` fail with
  `TenantNotAvailableError` in the docker env. Pre-existing — **not** a regression signal. Say so when reporting.
- Report failures with output; never claim green without running.
- Frontend: `vitest`.

<!-- TODO(Balaji): how to run the suite locally on Windows vs docker, coverage expectations -->
