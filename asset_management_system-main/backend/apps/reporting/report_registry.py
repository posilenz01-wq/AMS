"""
Report Configuration Registry.

Stores the report-specific config (queryset factory, serializer class,
permission class) for each generic report table.  This deliberately lives
in the ``reporting`` app rather than in ``table_config`` because these are
report-only concerns — the generic ``TableConfig`` dataclass is shared by
non-report tables (e.g. asset listings) and must not carry report-specific
fields.

Usage
-----
From ``table_config/configs/reports.py`` (called at startup via
``ReportingConfig.ready()``)::

    from apps.reporting.report_registry import ReportConfig, register

    register("report_asset_live", ReportConfig(
        queryset_factory=_asset_live_queryset,
        serializer_class=ReportAssetLiveSerializer,
        permission_class=HasAssetReportPermission,
    ))

From views / tasks::

    from apps.reporting.report_registry import get as get_report_config

    report_config = get_report_config(table_name)
    if report_config is None:
        raise NotFound(...)
    qs = report_config.queryset_factory(user=request.user)
    serializer = report_config.serializer_class(qs, many=True)
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Optional, Type

from rest_framework.permissions import BasePermission


@dataclass
class ReportConfig:
    """
    Report-specific configuration for a single generic report table.

    Fields
    ------
    queryset_factory : Callable[[user], QuerySet]
        Returns the base queryset (role-scoped, select_related, annotated).
        Receives the requesting user as the sole keyword argument.
    serializer_class : type
        DRF serializer class used to render each row.
    permission_class : type[BasePermission]
        DRF permission class that guards the data and export endpoints for
        this report.  ``get_permissions()`` in the generic views instantiates
        this alongside ``IsAuthenticated``.
    """

    queryset_factory: Callable[..., Any]
    serializer_class: Type[Any]
    permission_class: Type[BasePermission]


# ---------------------------------------------------------------------------
# Module-level registry
# ---------------------------------------------------------------------------

_registry: dict[str, ReportConfig] = {}


def register(table_name: str, config: ReportConfig) -> None:
    """Register a ``ReportConfig`` for *table_name*."""
    _registry[table_name] = config


def get(table_name: str) -> Optional[ReportConfig]:
    """Return the ``ReportConfig`` for *table_name*, or ``None`` if not found."""
    return _registry.get(table_name)


def all_configs() -> dict[str, ReportConfig]:
    """Return a snapshot of all registered report configs."""
    return dict(_registry)
