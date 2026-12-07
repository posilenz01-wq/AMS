"""
Generic Celery export task for table_config-based reports.

Completely separate from the existing ``report_export_task`` in
``apps/reporting/tasks.py`` — that task is left untouched for backward
compatibility.

Flow
----
1. Restore tenant context (same as existing task).
2. Resolve the registered ``ReportQuerysetConfig`` for ``table_name``.
3. Build the base queryset via ``queryset_factory(user=uploaded_by)``.
4. Apply user-provided filters using the same two filter backends the API
   view runs: the ``RuntimeDjangoFilterBackend`` FilterSet (from
   ``get_cached_filterset``) for static model fields, and the
   ``CustomFieldFilterBackend`` FilterSet (from
   ``build_custom_field_filterset``) for tenant-defined custom fields
   stored in the ``custom_fields`` JSONField. Both must be reused here or
   filters on custom-field columns (e.g. "Tag Type", "Demo") silently
   vanish from the downloaded file while still working in the list view
   (VAMSG-1705).
5. Serialize and project each row to only the **visible** columns supplied
   by the caller (computed server-side in ``GenericReportExportView`` from
   the user's saved preferences — the client never controls which columns
   appear in the file), one row at a time via a generator.
6. Export via ``ReportExportService`` and notify the user.

Note on memory (VAMSG-1616)
----------------------------
Steps 5-6 are streamed end-to-end: rows are pulled from the DB in bounded
pages (``queryset.iterator(chunk_size=...)``), serialized, projected, and
written to the output file one row at a time. No step materializes the
full result set as a list — a 30k-40k row report never holds more than a
small, bounded number of rows in memory at once, regardless of export
format (except PDF, which is inherently list-based — see
``ReportExportService.export_pdf``).
"""
from __future__ import annotations

import logging
from dataclasses import dataclass

import humanize
from celery import shared_task
from django.contrib.auth import get_user_model
from django.http import QueryDict
from django.utils import timezone

from apps.documents.serializers import DocumentSerializer
from apps.multi_tenancy.models import ClientOrganization
from apps.multi_tenancy.service import setup_tenant_database
from apps.multi_tenancy.tenant_context import tenant_context
from apps.notifications.models import NotificationType
from apps.notifications.services import NotificationService
from apps.reporting.services.report_export_service import ReportExportService
from apps.reporting.report_registry import get as get_report_config

User = get_user_model()
logger = logging.getLogger(__name__)

# Params that arrive in the filters dict but are NOT ORM filter expressions.
_NON_FILTER_PARAMS = frozenset(
    {"export_format", "limit", "offset", "page", "paginate", "ordering", "cf"}
)

# Rows are fetched from the DB in pages of this size (via QuerySet.iterator())
# instead of caching the entire result set at once — reports like
# "report_asset_live" can span the whole asset table with several
# select_related/prefetch_related joins, which otherwise holds every row's
# model instances (and their prefetched relations) in memory simultaneously.
_QUERYSET_CHUNK_SIZE = 2000


@dataclass
class _SimpleReportLabel:
    """Minimal stand-in for ReportType so ReportExportService can name the file."""
    id: str
    name: str


@shared_task(bind=True)
def generic_report_export_task(
    self,
    company_id: str,
    table_name: str,
    filters: dict | None = None,
    user_id: str | None = None,
    export_format: str | None = None,
    visible_columns: list[dict] | None = None,
):
    """
    Export a generic report based on ``table_name``.

    Parameters
    ----------
    company_id : str
        ClientOrganization UUID (used to set tenant context).
    table_name : str
        Registered table name, e.g. ``"report_asset_live"``.
    filters : dict | None
        Raw query params forwarded from the request.  Non-ORM params
        (``export_format``, ``limit``, etc.) are stripped before filtering.
    user_id : str | None
        UUID of the requesting user.
    export_format : str
        One of ``"csv"``, ``"excel"``, ``"pdf"``, ``"json"``.
    visible_columns : list[dict] | None
        Each entry is ``{"key": "<serializer-output-key>", "label": "<header>"}``.
        Rows in the exported file are projected to these columns only.
        When ``None``, all columns are included.
    """
    try:
        if export_format not in ("csv", "excel", "pdf", "json"):
            raise ValueError(
                f"Invalid export_format '{export_format}'. "
                "Supported: csv, excel, pdf, json."
            )

        if not filters:
            filters = {}

        client_org = ClientOrganization.objects.filter(id=company_id).first()
        if not client_org:
            raise ValueError(f"ClientOrganization not found for company_id: {company_id}")

        setup_tenant_database(client_org)

        with tenant_context(company_id):
            uploaded_by = User.objects.filter(id=user_id).first() if user_id else None

            try:
                report_config = get_report_config(table_name)
                if report_config is None:
                    raise ValueError(f"No report config registered for table_name: '{table_name}'")

                # 1. Base queryset (role-scoped, select_related, annotated).
                queryset = report_config.queryset_factory(user=uploaded_by)

                # Build a QueryDict from the plain dict; strip non-filter params.
                # Shared by both filter steps below.
                qd = QueryDict(mutable=True)
                for k, v in filters.items():
                    if k not in _NON_FILTER_PARAMS and v is not None:
                        qd[k] = v

                # 2a. Apply user-provided ORM filters via the same FilterSet used
                #    in GenericReportDataView (RuntimeDjangoFilterBackend).
                try:
                    from apps.table_config.services.runtime_filter import get_cached_filterset
                    filterset_class = get_cached_filterset(table_name)
                    if filterset_class is not None:
                        filterset = filterset_class(data=qd, queryset=queryset)
                        queryset = filterset.qs
                except Exception as filter_err:
                    logger.warning(
                        "generic_report_export_task: filter application failed for '%s': %s",
                        table_name, filter_err, exc_info=True,
                    )
                    # Proceed with unfiltered queryset rather than failing the export.

                # 2b. Apply user-provided custom-field (JSONField) filters via the
                #    same FilterSet used in GenericReportDataView
                #    (CustomFieldFilterBackend). Without this step, filters on
                #    tenant-defined custom fields (e.g. "Tag Type", "Demo",
                #    "Tag Down", "Installation Company") are silently dropped
                #    from exports even though they're respected in the list view,
                #    because get_cached_filterset's FilterSet is built only from
                #    the report's static config.columns, which never include
                #    custom fields (those are injected at request time).
                try:
                    from apps.table_config.registry import registry as table_config_registry
                    from apps.table_config.services.runtime_filter import build_custom_field_filterset
                    from apps.table_config.services.schema_generator import _get_cf_column_dicts

                    table_config = table_config_registry.get(table_name)
                    if table_config and table_config.content_type_label:
                        app_label, model_name = table_config.content_type_label.split(".", 1)
                        from django.apps import apps as django_apps
                        model_class = django_apps.get_model(app_label, model_name)

                        if getattr(model_class, "CUSTOM_FIELD_ENABLED", False):
                            cf_columns = _get_cf_column_dicts(table_config.content_type_label)
                            cf_filterset_class = build_custom_field_filterset(model_class, cf_columns)
                            if cf_filterset_class is not None:
                                cf_filterset = cf_filterset_class(data=qd, queryset=queryset)
                                queryset = cf_filterset.qs
                except Exception as cf_filter_err:
                    logger.warning(
                        "generic_report_export_task: custom-field filter application "
                        "failed for '%s': %s",
                        table_name, cf_filter_err, exc_info=True,
                    )
                    # Proceed without the custom-field filter rather than failing the export.

                # 3-4. Serialize + project to visible columns, one row at a
                #    time. Rows are pulled from the DB via queryset.iterator()
                #    in bounded pages, and each row is serialized and
                #    reprojected to visible columns individually rather than
                #    building the full "all rows serialized" list and then a
                #    second "all rows projected" list — at 30k-40k rows,
                #    holding two full in-memory copies of the result set
                #    (plus the file writer's own buffered copy downstream)
                #    was the source of the worker memory spike reported in
                #    VAMSG-1616. child.to_representation(obj) is exactly what
                #    ListSerializer.to_representation() calls per item under
                #    many=True, so per-row output is unchanged.
                #
                #    ReportDataMapper resolves dot-path keys (e.g.
                #    "custom_fields_detail.purchase_year"), unwraps CHOICES/
                #    MULTI_CHOICES to label strings, and emits each row keyed
                #    by the column label so the exported file headers match
                #    exactly what the user sees on screen.
                from apps.reporting.services.data_mapper import ReportDataMapper

                child_serializer = report_config.serializer_class()

                def _export_rows():
                    cols = visible_columns
                    for obj in queryset.iterator(chunk_size=_QUERYSET_CHUNK_SIZE):
                        row = child_serializer.to_representation(obj)
                        if not cols:
                            cols = [{"key": k, "label": k} for k in row.keys()]
                            logger.warning(
                                "generic_report_export_task: no visible_columns "
                                "supplied for '%s'; falling back to all %d keys "
                                "from first row.",
                                table_name, len(cols),
                            )
                        yield ReportDataMapper.map_row_for_export(row, cols)

                # 5. Export.
                report_label = _SimpleReportLabel(
                    id=table_name,
                    name=table_name.replace("_", " ").title(),
                )

                if export_format == "csv":
                    document = ReportExportService.export_csv(
                        _export_rows(), user=uploaded_by, report_type=report_label
                    )
                elif export_format == "excel":
                    document = ReportExportService.export_excel(
                        _export_rows(), user=uploaded_by, report_type=report_label
                    )
                elif export_format == "pdf":
                    document = ReportExportService.export_pdf(
                        _export_rows(), user=uploaded_by, report_type=report_label
                    )
                else:  # json
                    document = ReportExportService.export_json(
                        _export_rows(), user=uploaded_by, report_type=report_label
                    )

                public_sas_url = document.get_download_url(expire_seconds=1209600)
                document_data = DocumentSerializer(document).data
                document_data.update({"public_sas_url": public_sas_url})

                notification_context = {
                    "user": {
                        "first_name": uploaded_by.first_name if uploaded_by else "User",
                        "username": uploaded_by.username if uploaded_by else "User",
                        "last_name": uploaded_by.last_name if uploaded_by else "",
                        "email": uploaded_by.email if uploaded_by else "-",
                    },
                    "report": {
                        "title": report_label.name,
                        "report_type": report_label.id,
                        "generated_at": timezone.now().strftime("%Y-%m-%dT%H:%M:%S.%f"),
                        "file_size_display": humanize.naturalsize(document.file_size),
                        "download_url": public_sas_url,
                    },
                    "expiry_hours": 24,
                }
                NotificationService.create_notification(
                    uploaded_by, NotificationType.REPORT_DOWNLOAD, notification_context
                )

                return {
                    "id": str(self.request.id),
                    "status": "SUCCESS",
                    "document": document_data,
                }

            except Exception as inner_exc:
                logger.error(
                    "generic_report_export_task inner error for '%s': %s",
                    table_name, inner_exc, exc_info=True,
                )
                context_data = {
                    "user": {
                        "first_name": uploaded_by.first_name if uploaded_by else "User",
                        "username": uploaded_by.username if uploaded_by else "User",
                        "last_name": uploaded_by.last_name if uploaded_by else "",
                        "email": uploaded_by.email if uploaded_by else "-",
                    },
                    "report": {
                        "title": table_name.replace("_", " ").title(),
                        "report_type": table_name,
                        "requested_at": timezone.now().isoformat(),
                    },
                }
                NotificationService.create_notification(
                    uploaded_by, NotificationType.REPORT_GENERATION_FAILED, context_data
                )
                raise

    except Exception as exc:
        logger.error(
            "generic_report_export_task failed for '%s': %s",
            table_name, exc, exc_info=True,
        )
        # Re-raise (rather than returning a FAILURE-shaped dict) so Celery
        # marks the task itself as FAILED — otherwise the task "succeeds"
        # with a failure payload that nothing ever inspects, and a hung/
        # errored export looks identical to one still in progress.
        raise
