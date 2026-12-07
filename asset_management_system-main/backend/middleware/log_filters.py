"""
Logging infrastructure for observability context injection.

Provides:
  - set_log_context / clear_log_context  : called by TenantMiddleware per request
  - ObservabilityContextFilter           : kept for direct filter attachment (legacy)
  - ObservabilityJsonFormatter           : custom JsonFormatter that injects trace_id,
      span_id, tenant_id, and service into every JSON log line and renames the standard
      asctime/levelname fields to timestamp/level for Loki label extraction.

Why a custom formatter instead of relying on rename_fields kwarg + separate filter?
  - python-json-logger v3 passes kwargs through Python's dictConfig "()"-factory path;
    the `format` key (not `fmt`) causes a kwarg mismatch that silently drops rename_fields.
  - Attaching a logging.Filter to a handler via dictConfig is fragile: if the filter
    class fails to import at config time, dictConfig swallows the error and the handler
    is created without any filter.
  - A single subclass centralises both concerns and is impossible to misconfigure.

Usage in Django LOGGING (settings/base.py):
    "formatters": {
        "json": {
            "()": "middleware.log_filters.ObservabilityJsonFormatter",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "json",
            # No separate "filters" entry needed — formatter handles injection.
        },
    },
"""

import logging
import threading

from django.conf import settings
from pythonjsonlogger import jsonlogger

# ---------------------------------------------------------------------------
# Thread-local tenant context
# ---------------------------------------------------------------------------
_ctx = threading.local()


def set_log_context(tenant_id: str | None = None) -> None:
    """Called by TenantMiddleware at the start of each request."""
    _ctx.tenant_id = tenant_id or "unknown"


def clear_log_context() -> None:
    """Called by TenantMiddleware at the end of each request."""
    _ctx.tenant_id = None


# ---------------------------------------------------------------------------
# Legacy filter (kept so existing code that references it doesn't break)
# ---------------------------------------------------------------------------
class ObservabilityContextFilter(logging.Filter):
    """
    Injects trace_id, span_id, tenant_id, and service into every log record.
    Works even when OTEL is not active (graceful fallback to empty strings).

    This class is kept for backwards compatibility.  Prefer
    ObservabilityJsonFormatter which combines formatting + injection in one
    class and is immune to dictConfig filter-attachment failures.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            from opentelemetry import trace  # noqa: PLC0415
            span = trace.get_current_span()
            ctx = span.get_span_context()
            if ctx and ctx.is_valid:
                record.trace_id = format(ctx.trace_id, "032x")
                record.span_id = format(ctx.span_id, "016x")
            else:
                record.trace_id = ""
                record.span_id = ""
        except Exception:
            record.trace_id = ""
            record.span_id = ""

        record.tenant_id = getattr(_ctx, "tenant_id", "unknown") or "unknown"
        record.service = getattr(settings, "OTEL_SERVICE_NAME", "asset-management-backend")
        return True


# ---------------------------------------------------------------------------
# Combined formatter — injects context AND renames fields
# ---------------------------------------------------------------------------
_FILTER = ObservabilityContextFilter()


class ObservabilityJsonFormatter(jsonlogger.JsonFormatter):
    """
    JSON log formatter that:
      1. Injects trace_id, span_id, tenant_id, service on every record.
      2. Renames asctime → timestamp and levelname → level.
      3. Produces single-line JSON consumed by Promtail / Loki.

    Configure in Django LOGGING:
        "formatters": {
            "json": {
                "()": "middleware.log_filters.ObservabilityJsonFormatter",
            },
        },
    No additional "filters" entry is required on the handler.
    """

    # Fields to include in the format string (controls ordering in output)
    _FMT = "%(timestamp)s %(level)s %(name)s %(message)s"

    def __init__(self, *args, **kwargs):
        # Default format when no fmt/format kwarg is supplied by dictConfig
        if not args and "fmt" not in kwargs and "format" not in kwargs:
            args = (self._FMT,)
        super().__init__(*args, **kwargs)

    def format(self, record: logging.LogRecord) -> str:  # type: ignore[override]
        # 1. Inject observability context onto the record
        _FILTER.filter(record)

        # 2. Rename asctime → timestamp and levelname → level *before* the
        #    parent formatter serialises the record so the renamed keys appear
        #    in the JSON output.
        record.timestamp = self.formatTime(record, self.datefmt)
        record.level = record.levelname

        return super().format(record)
