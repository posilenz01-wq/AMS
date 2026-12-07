"""
Generic report data and export views.

These views are completely additive — existing views in ``views.py`` are
untouched.

Endpoints registered in ``urls.py``:
    GET /api/v1/reports/generic/<table_name>/data/
    GET /api/v1/reports/generic/<table_name>/export/

Design
------
- ``GenericReportDataView`` delegates queryset building to the
  ``ReportQuerysetConfig`` registered for *table_name* and then runs
  ``RuntimeDjangoFilterBackend`` to apply user-provided column filters.
  The view sets ``self.table_config_name`` as an instance attribute
  *before* calling ``filter_queryset()`` — this is how
  ``RuntimeDjangoFilterBackend`` discovers which FilterSet to use.

- ``GenericReportExportView`` fetches the user's current merged schema
  server-side (so the client cannot manipulate which columns appear in
  the file), extracts visible column keys, and dispatches
  ``generic_report_export_task``.
"""
from __future__ import annotations

import logging

from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.generics import GenericAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from apps.core.company_context import get_current_company_id
from apps.core.pagination import StandardResultsSetPagination
from apps.table_config.services.schema_generator import generate_table_schema
from apps.table_config.services.runtime_backends import (
    RuntimeDjangoFilterBackend,
    RuntimeOrderingBackend,
    CustomFieldFilterBackend,
    CustomFieldOrderingBackend,
)

from apps.reporting.report_registry import get as get_report_config
from apps.reporting.permissions import DEFAULT_REPORT_PERMISSION
from apps.reporting.generic_tasks import generic_report_export_task

logger = logging.getLogger(__name__)

_VALID_EXPORT_FORMATS = frozenset({"csv", "excel", "pdf", "json"})


def _get_platform(request) -> str:
    """Mirror the helper from table_config/views.py without importing it."""
    from apps.table_config.models import UserTablePreference

    client = request.headers.get("requesting-client", "")
    return (
        UserTablePreference.Platform.MOBILE
        if client == UserTablePreference.Platform.MOBILE
        else UserTablePreference.Platform.WEB
    )


class GenericReportDataView(GenericAPIView):
    """
    GET /api/v1/reports/generic/<table_name>/data/

    Returns paginated, filtered report data for any registered
    ``report_*`` table.

    Filtering
    ---------
    Query parameters follow the same ``<filter_key>__<operator>=<value>``
    convention used by the asset list grid (``RuntimeDjangoFilterBackend``).
    The available filter params for a given report are described in the
    corresponding ``GET /api/v1/table-config/<table_name>/schema/`` response.
    """

    filter_backends = [
        RuntimeDjangoFilterBackend,
        RuntimeOrderingBackend,
        CustomFieldFilterBackend,
        CustomFieldOrderingBackend,
    ]
    pagination_class = StandardResultsSetPagination

    def get_permissions(self):
        table_name = self.kwargs.get("table_name", "")
        report_config = get_report_config(table_name)
        permission_class = report_config.permission_class if report_config else DEFAULT_REPORT_PERMISSION
        return [IsAuthenticated(), permission_class()]

    def get(self, request, table_name: str):
        # Set the instance attribute that RuntimeDjangoFilterBackend reads via
        # getattr(view, "table_config_name", None).  Must be set before
        # filter_queryset() is called.
        self.table_config_name = table_name

        report_config = get_report_config(table_name)
        if report_config is None:
            raise NotFound(f"No report configured for '{table_name}'.")

        queryset = report_config.queryset_factory(user=request.user)
        queryset = self.filter_queryset(queryset)

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = report_config.serializer_class(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = report_config.serializer_class(queryset, many=True)
        return Response(serializer.data)


class GenericReportExportView(GenericAPIView):
    """
    GET /api/v1/reports/generic/<table_name>/export/?export_format=<fmt>[&filters...]

    Dispatches an async Celery task to build and upload the report file.
    Returns HTTP 202 immediately with a ``task_id`` for polling.

    The set of columns included in the exported file is determined
    server-side from the user's current saved preferences for *table_name*,
    so the client cannot request columns the user has hidden.
    """

    def get_permissions(self):
        table_name = self.kwargs.get("table_name", "")
        report_config = get_report_config(table_name)
        permission_class = report_config.permission_class if report_config else DEFAULT_REPORT_PERMISSION
        return [IsAuthenticated(), permission_class()]

    def get(self, request, table_name: str):
        if get_report_config(table_name) is None:
            raise NotFound(f"No report configured for '{table_name}'.")
        export_format = request.query_params.get("export_format")
        if export_format not in _VALID_EXPORT_FORMATS:
            raise ValidationError(
                f"Invalid export_format '{export_format}'. "
                f"Valid options: {', '.join(sorted(_VALID_EXPORT_FORMATS))}."
            )

        # Resolve visible columns server-side from the user's saved preferences.
        platform = _get_platform(request)
        try:
            schema = generate_table_schema(
                table_name=table_name,
                user=request.user,
                platform=platform,
            )
        except Exception as schema_err:
            logger.error(
                "GenericReportExportView: failed to generate schema for '%s': %s",
                table_name, schema_err, exc_info=True,
            )
            raise ValidationError("Unable to resolve report schema.")

        visible_columns = [
            {"key": col["key"], "label": col["label"]}
            for col in schema.get("columns", [])
            if col.get("visible", True)
        ]

        filters = {
            key: values[0] if values else None
            for key, values in request.query_params.lists()
        }

        company_id = get_current_company_id()
        user_id = str(request.user.id) if request.user else None

        task = generic_report_export_task.delay(
            company_id=company_id,
            table_name=table_name,
            filters=filters,
            user_id=user_id,
            export_format=export_format,
            visible_columns=visible_columns,
        )

        return Response(
            {
                "task_id": task.id,
                "message": (
                    "Report export task has been initiated. "
                    "Please check Notifications in a few moments."
                ),
            },
            status=status.HTTP_202_ACCEPTED,
        )
