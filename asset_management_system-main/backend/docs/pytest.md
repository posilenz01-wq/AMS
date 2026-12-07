# Pytest Reference — Asset Management System Backend

All commands are run from the `backend/` directory (or inside the container).

---

## Setup

### Installed packages (`requirements.txt`)
| Package | Version | Purpose |
|---------|---------|---------|
| `pytest` | 7.4.3 | Core test runner |
| `pytest-django` | 4.5.2 | Django integration (DB, settings, fixtures) |
| `factory-boy` | 3.3.0 | Model factories |

### `pytest.ini` (active config)
```ini
[pytest]
DJANGO_SETTINGS_MODULE = settings.development
python_files = tests.py test_*.py *_tests.py
addopts = --strict-markers --no-migrations --reuse-db
markers =
    slow: marks tests as slow (deselect with '-m "not slow"')
    integration: marks tests as integration tests
    unit: marks tests as unit tests
```

Key flags explained:
- `--strict-markers` — unknown `@pytest.mark.*` labels fail the run instead of being silently ignored.
- `--no-migrations` — creates tables directly from models (faster; requires `pytest-django`).
- `--reuse-db` — keeps the test DB between runs; only recreates when models change.

---

## Running Tests

### Run everything
```bash
pytest
```

### Run a single app
```bash
pytest apps/workflows/
pytest apps/custom_forms/
pytest apps/assets/
```

### Run a single test file
```bash
pytest apps/workflows/tests/test_workflow_api.py
```

### Run a single test class or function
```bash
pytest apps/workflows/tests/test_workflow_api.py::WorkflowTemplateAPITest
pytest apps/workflows/tests/test_workflow_api.py::WorkflowTemplateAPITest::test_list_templates
```

### Filter by marker
```bash
pytest -m unit
pytest -m integration
pytest -m slow
pytest -m "not slow"
pytest -m "unit and not slow"
```

### Filter by name substring (`-k`)
```bash
pytest -k "workflow"
pytest -k "template and not delete"
```

---

## Verbosity & Output

| Flag | Effect |
|------|--------|
| `-v` | One line per test with PASS/FAIL |
| `-vv` | Full diffs on assertion failures |
| `-q` | Minimal output (dots only) |
| `-s` | Disable stdout capture (print statements visible) |
| `--tb=short` | Shorter tracebacks (default in CI) |
| `--tb=long` | Full tracebacks |
| `--tb=no` | No traceback, just counts |
| `--no-header` | Suppress the pytest header line |

```bash
# Recommended for local development
pytest -v --tb=short

# Quick sanity check
pytest -q --tb=no

# Debug a single failing test
pytest -s -vv apps/workflows/tests/test_workflow_api.py::WorkflowTemplateAPITest::test_create
```

---

## Database Flags

| Flag | Effect |
|------|--------|
| `--reuse-db` | Reuse existing test DB (default via `addopts`) |
| `--create-db` | Force-recreate the test DB this run |
| `--no-migrations` | Skip migrations; build schema directly (default via `addopts`) |

Force a DB rebuild after model changes:
```bash
pytest --create-db
```

---

## Exit Codes

| Code | Meaning |
|------|---------|
| `0` | All tests passed |
| `1` | One or more tests failed |
| `2` | Interrupted (e.g. Ctrl-C) |
| `3` | Internal pytest error |
| `4` | Command-line usage error |
| `5` | No tests were collected |

---

## Test Stats & Reports

### Summary line (always shown)
```
===== 42 passed, 3 failed, 1 skipped in 8.43s =====
```

### Short summary of failures only (`-r`)
```bash
pytest -r f          # failed
pytest -r e          # errors
pytest -r s          # skipped
pytest -r x          # xfailed
pytest -r p          # passed
pytest -r fEs        # failed + errors + skipped (combined)
pytest -r a          # all (except passed)
```

### JUnit XML export (for CI / test dashboards)
```bash
pytest --junitxml=reports/junit.xml
```
The XML file includes per-test classname, name, time, and failure message. Compatible with GitLab CI, Azure DevOps, and Jenkins.

### Terminal duration report
```bash
# Show slowest 10 tests
pytest --durations=10

# Show ALL test durations
pytest --durations=0
```

### Coverage (requires `pytest-cov` — not currently installed)
```bash
# Install first:
pip install pytest-cov

# Run with coverage
pytest --cov=apps --cov-report=term-missing

# Generate HTML coverage report
pytest --cov=apps --cov-report=html:reports/coverage/

# Fail if coverage drops below threshold
pytest --cov=apps --cov-fail-under=80
```

---

## Running Inside Docker

```bash
# One-off run
docker-compose exec backend pytest

# With flags
docker-compose exec backend pytest -v --tb=short apps/custom_forms/

# Force DB rebuild inside container
docker-compose exec backend pytest --create-db
```

---

## Fixtures (`conftest.py`)

Defined in `backend/conftest.py` and available to all tests:

| Fixture | Scope | Description |
|---------|-------|-------------|
| `api_client` | function | Unauthenticated `APIClient` |
| `admin_user` | function | Superuser (`admin@example.com`) |
| `authenticated_client` | function | `APIClient` force-authenticated as admin |
| `regular_user` | function | Standard user (`user@example.com`) |
| `authenticated_regular_client` | function | `APIClient` force-authenticated as regular user |

### Multi-tenant fixture pattern
Tests that exercise company-scoped models must set the company context:

```python
from apps.core.company_context import set_current_company_id

@pytest.fixture(autouse=True)
def set_company(company):
    set_current_company_id(company.id)
    yield
    set_current_company_id(None)
```

---

## Markers

Declare on test classes or functions:

```python
import pytest

@pytest.mark.unit
def test_slug_validation():
    ...

@pytest.mark.integration
class TestWorkflowAPI:
    ...

@pytest.mark.slow
def test_bulk_import():
    ...
```

Unknown markers are **errors** (enforced by `--strict-markers`). Add new markers to `pytest.ini` before using them.

---

## Useful One-liners

```bash
# Collect (discover) tests without running them
pytest --collect-only

# Count tests per file
pytest --collect-only -q

# Stop after first failure
pytest -x

# Stop after N failures
pytest --maxfail=3

# Re-run only the last failed tests (requires pytest-cache)
pytest --lf

# Run last-failed first, then the rest
pytest --ff

# Parametrize output: show parameter values
pytest -v --tb=short -k "not slow"
```

---

## CI / Pipeline Integration

The GitHub Actions workflow triggers backend tests when files under `backend/` change. The recommended CI command:

```bash
pytest --junitxml=reports/junit.xml --tb=short -q
```

GitLab CI artifact config (add to `.gitlab-ci.yml`):
```yaml
test:backend:
  script:
    - cd backend
    - pytest --junitxml=reports/junit.xml --tb=short -q
  artifacts:
    reports:
      junit: backend/reports/junit.xml
    when: always
```
