"""
ObservabilityConfig — Django AppConfig that bootstraps the OpenTelemetry SDK.

Why a dedicated app (not apps.core)?
- apps.core is a shared utilities module (middleware, permissions, serializers).
  It should not own process-level infrastructure startup.
- Observability is cross-cutting and belongs in SHARED_APPS, not per-tenant apps.
- A standalone app makes the dependency explicit and toggle-able.

Placement in INSTALLED_APPS:
- Must be in SHARED_APPS so it is loaded once per process, not per tenant.
- Listed early (after Django internals, before project apps) so OTEL
  instrumentation patches are applied before other apps' ready() hooks run.
"""

import logging
import sys

from django.apps import AppConfig

logger = logging.getLogger(__name__)

# Management commands that start a process but do not serve requests.
# OTEL SDK connection errors during these commands would be noise.
_SKIP_COMMANDS = frozenset(
    {"migrate", "makemigrations", "collectstatic", "shell", "dbshell", "test"}
)


class ObservabilityConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.observability"
    verbose_name = "Observability"

    def ready(self) -> None:
        """
        Initialize OpenTelemetry tracing and structured logging.

        Called exactly once per Django process after all apps are loaded.
        Guards:
          - skipped for non-server management commands (migrate, etc.)
          - skipped when OTEL_EXPORTER_OTLP_ENDPOINT is not set
            (local dev without a collector, CI, unit tests)
        """
        if len(sys.argv) > 1 and sys.argv[1] in _SKIP_COMMANDS:
            return

        from django.conf import settings
        endpoint = settings.OTEL_EXPORTER_OTLP_ENDPOINT
        if not endpoint:
            logger.debug(
                "OTEL_EXPORTER_OTLP_ENDPOINT not set — "
                "skipping observability initialisation (local/test environment)."
            )
            return

        try:
            from observability_config import initialize_observability  # noqa: PLC0415

            initialize_observability()
            logger.info(
                "OpenTelemetry SDK initialised. Exporting to %s", endpoint
            )
        except Exception as exc:  # pragma: no cover
            # Non-fatal: the app must still start even if the collector is down.
            logger.warning(
                "Observability initialisation failed (non-fatal): %s",
                exc,
                exc_info=True,
            )
