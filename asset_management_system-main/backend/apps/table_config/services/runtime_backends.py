"""
Runtime DRF filter backends for the table_config cf=true path.

RuntimeDjangoFilterBackend
    Replaces DjangoFilterBackend when ?cf=true is present.
    Resolves the FilterSet class from the runtime cache keyed by
    view.table_config_name.  Automatically applies .distinct() when
    any O2M column's filter_key appears in the request query params.

RuntimeOrderingBackend
    Replaces OrderingFilter when ?cf=true is present.
    Builds the valid-field whitelist from the table_config registry
    (keyed by view.table_config_name).  O2M columns are excluded
    automatically: their sort_key is "" so they never appear in the list.

CustomFieldOrderingBackend
    Handles ordering by custom fields stored in the ``custom_fields``
    JSONField.  Fetches ``CustomFieldDefinition`` rows for the current
    company at request time and applies ``.order_by()`` when the
    ``ordering`` param matches a custom-field sort key.  Must run AFTER
    ``RuntimeOrderingBackend`` so that static ordering is applied first.

Security/access-control backends (RoleLocationAccessFilterBackend,
RoleCategoryAccessFilterBackend, RoleStatusVisibilityFilterBackend,
DisposedAssetFilterBackend) are NOT part of these backends — they
always run regardless of the cf flag.
"""
from __future__ import annotations

import logging

from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import OrderingFilter

from apps.table_config.registry import registry
from apps.table_config.services.runtime_filter import (
    get_cached_filterset,
    get_cached_ordering_fields,
)

logger = logging.getLogger(__name__)


class RuntimeDjangoFilterBackend(DjangoFilterBackend):
    """
    DjangoFilterBackend subclass driven by the table_config registry.

    The FilterSet class is resolved via ``get_cached_filterset(view.table_config_name)``.
    A ``view.table_config_name`` attribute must be set on the view; if absent,
    this backend behaves as a no-op (returns the queryset unfiltered).

    O2M column filter detection
    ----------------------------
    Filtering across a OneToMany join produces one row per matching related
    object rather than one row per root instance.  When any O2M column's
    filter_key appears in the request params (via startswith — the actual
    param includes the operator suffix, e.g. "warranties__warranty_to__lte"),
    ``.distinct()`` is appended to the queryset to collapse duplicates.
    """

    def get_filterset_class(self, view, queryset=None):
        """
        Return the FilterSet class for the view's registered table.

        Delegates to ``get_cached_filterset`` which builds and caches the
        class on first call.  Returns ``None`` (no-op) when the view does not
        declare ``table_config_name``.
        """
        table_name = getattr(view, "table_config_name", None)
        if not table_name:
            return None
        return get_cached_filterset(table_name)

    def filter_queryset(self, request, queryset, view):
        """
        Apply the FilterSet and, when necessary, ``.distinct()``.

        After the parent ``DjangoFilterBackend.filter_queryset`` runs, this
        method inspects the request query params for any O2M column
        ``filter_key`` prefixes.  If found, ``.distinct()`` is appended to
        collapse the duplicate rows that a JOIN over a 1:M relation produces.
        """
        queryset = super().filter_queryset(request, queryset, view)

        # Apply .distinct() if any O2M column filter_key was used.
        table_name = getattr(view, "table_config_name", None)
        if table_name:
            config = registry.get(table_name)
            if config:
                used_params = set(request.query_params.keys())  # type: ignore[attr-defined]
                for col in config.columns:
                    if (
                        getattr(col, "relation_type", "direct") == "o2m"
                        and col.filter_key
                        # param key includes operator suffix: use startswith
                        and any(p.startswith(col.filter_key) for p in used_params)
                    ):
                        logger.debug(
                            "table_config: applying .distinct() for O2M filter on '%s'",
                            col.filter_key,
                        )
                        return queryset.distinct()

        return queryset


class RuntimeOrderingBackend(OrderingFilter):
    """
    OrderingFilter subclass driven by the table_config registry.

    The valid-field whitelist is built from ``get_cached_ordering_fields(view.table_config_name)``.
    O2M columns are excluded by the cache builder (their sort_key is "").
    Falls back to the default DRF behaviour if ``view.table_config_name`` is absent.
    """

    def get_valid_fields(self, queryset, view, context=None):
        """
        Return the whitelist of sortable static fields for the view's table.

        Builds the list from ``get_cached_ordering_fields``.  O2M columns are
        excluded by the cache builder (their ``sort_key`` is ``""``).
        Falls back to the default DRF behaviour if ``table_config_name`` is
        not set on the view.

        Custom-field ordering is handled by ``CustomFieldOrderingBackend``.

        Returns a list of ``(query_param_value, orm_field_path)`` tuples as
        expected by DRF's ``OrderingFilter``.
        """
        table_name = getattr(view, "table_config_name", None)
        if not table_name:
            return super().get_valid_fields(queryset, view, context or {})

        sort_keys = get_cached_ordering_fields(table_name)
        # DRF OrderingFilter expects a list of (query_param_value, orm_field) tuples.
        return [(sk, sk) for sk in sort_keys]


class CustomFieldOrderingBackend:
    """
    DRF filter backend that applies ordering by custom fields stored in the
    ``custom_fields`` JSONField on the model.

    Fetches ``CustomFieldDefinition`` rows for the current company at
    request time, builds the set of valid custom-field sort keys, and
    applies ``.order_by()`` when the ``ordering`` query param contains one.

    Must sit AFTER ``RuntimeOrderingBackend`` in the view's
    ``filter_backends`` list.  If the ``ordering`` param matches a static
    column, ``RuntimeOrderingBackend`` will already have applied it and this
    backend becomes a no-op.  If it matches a custom-field sort key this
    backend applies it; otherwise it is ignored gracefully.

    The view must set ``table_config_name``.  Custom fields are only
    considered when the model class has ``CUSTOM_FIELD_ENABLED = True``.
    """

    def filter_queryset(self, request, queryset, view):
        """
        Apply custom-field ordering from the ``ordering`` query param.

        Steps:
        1. Read the ``ordering`` param (respects DRF's ``ordering_param``,
           defaulting to ``"ordering"``).
        2. Resolve the model class from ``config.content_type_label``.
        3. Bail out if ``CUSTOM_FIELD_ENABLED`` is not set on the model.
        4. Fetch custom-field column dicts via ``_get_cf_column_dicts``
           (CompanyManager scopes to the current tenant automatically).
        5. Build a ``{sort_key: sort_key}`` map of valid CF ordering fields.
        6. Apply ``.order_by()`` for each requested field that matches a
           custom-field sort key.  Uses ``F().asc(nulls_last=True)`` /
           ``F().desc(nulls_last=True)`` so NULL rows always sort last
           regardless of direction, giving consistent ASC / DESC behaviour.
        """
        from django.db.models import F
        from apps.table_config.services.schema_generator import _get_cf_column_dicts

        table_name = getattr(view, "table_config_name", None)
        if not table_name:
            return queryset

        config = registry.get(table_name)
        if not config or not config.content_type_label:
            return queryset

        # Read the ordering param (honours any custom ordering_param on the view).
        ordering_param = getattr(view, "ordering_param", "ordering")
        raw = request.query_params.get(ordering_param, "")
        if not raw:
            return queryset

        requested_fields = [f.strip() for f in raw.split(",") if f.strip()]
        if not requested_fields:
            return queryset

        # Resolve model and check CUSTOM_FIELD_ENABLED.
        try:
            app_label, model_name = config.content_type_label.split(".", 1)
            from django.apps import apps as django_apps
            model_class = django_apps.get_model(app_label, model_name)
        except Exception:
            logger.exception(
                "table_config: error resolving model for content_type_label '%s' in table '%s'",
                config.content_type_label,
                table_name,
            )
            return queryset

        if not getattr(model_class, "CUSTOM_FIELD_ENABLED", False):
            return queryset

        # Build valid CF sort-key set.
        try:
            cf_sort_keys = {
                col_dict["sort_key"]
                for col_dict in _get_cf_column_dicts(config.content_type_label)
                if col_dict.get("sort_key")
            }
        except Exception:
            logger.exception(
                "table_config: error fetching custom-field sort keys for '%s'",
                table_name,
            )
            return queryset

        if not cf_sort_keys:
            return queryset

        # Build F()-based ordering expressions so NULLs always sort last,
        # keeping ASC and DESC consistent (no NULL-first flip in DESC).
        cf_ordering = []
        for field in requested_fields:
            is_desc = field.startswith("-")
            orm_field = field.lstrip("-")
            if orm_field in cf_sort_keys:
                expr = F(orm_field).desc(nulls_last=True) if is_desc else F(orm_field).asc(nulls_last=True)
                cf_ordering.append(expr)

        if cf_ordering:
            logger.debug(
                "table_config: CustomFieldOrderingBackend applying order_by %s for table '%s'",
                cf_ordering,
                table_name,
            )
            queryset = queryset.order_by(*cf_ordering)

        return queryset


class CustomFieldFilterBackend:
    """
    DRF filter backend for custom fields stored in a JSONField named
    ``custom_fields`` on the model.

    Fetches ``CustomFieldDefinition`` rows for the current company at
    request time, synthesises column dicts, builds a per-request FilterSet,
    and applies it to the queryset.

    This backend must sit AFTER ``RuntimeDjangoFilterBackend`` in the view's
    ``filter_backends`` list so that the main static filters run first.

    The view must set ``table_config_name`` — same as for the static backends.
    Custom fields are only applied when the model class has
    ``CUSTOM_FIELD_ENABLED = True`` (set by ``CustomFieldModelMixin``).
    """

    def filter_queryset(self, request, queryset, view):
        """
        Apply custom-field (JSONField) filters from the request query params.

        Steps:
        1. Resolve the model class from ``config.content_type_label``.
        2. Bail out if ``CUSTOM_FIELD_ENABLED`` is not set on the model.
        3. Fetch ``CustomFieldDefinition`` rows for the current company
           via ``_get_cf_column_dicts`` (CompanyManager scopes automatically).
        4. Build a per-request ``FilterSet`` for the custom field columns.
        5. Apply the FilterSet and return the filtered queryset.

        Logs filterset validation errors at DEBUG level rather than raising,
        so a bad CF filter query param degrades gracefully.
        """
        from apps.table_config.registry import registry
        from apps.table_config.services.runtime_filter import build_custom_field_filterset
        from apps.table_config.services.schema_generator import _get_cf_column_dicts

        table_name = getattr(view, "table_config_name", None)
        if not table_name:
            logger.info(
                "table_config: no table_config_name on view '%s', skipping CustomFieldFilterBackend",
                view.__class__.__name__,
            )
            return queryset

        config = registry.get(table_name)
        if not config or not config.content_type_label:
            logger.info(
                "table_config: no content_type_label for table '%s', skipping CustomFieldFilterBackend",
                table_name,
            )
            return queryset

        # Resolve the model class.
        try:
            app_label, model_name = config.content_type_label.split(".", 1)
            from django.apps import apps as django_apps
            model_class = django_apps.get_model(app_label, model_name)
        except Exception:
            logger.exception(
                "table_config: error resolving model for content_type_label '%s' in table '%s'",
                config.content_type_label,
                table_name,
            )
            return queryset

        if not getattr(model_class, "CUSTOM_FIELD_ENABLED", False):
            logger.info(
                "table_config: custom fields not enabled for table '%s' (content_type_label '%s')",
                table_name,
                config.content_type_label,
            )
            return queryset

        cf_columns = _get_cf_column_dicts(config.content_type_label)
        if not cf_columns:
            logger.info(
                    "table_config: no custom fields defined for table '%s' (content_type_label '%s')", 
                    table_name,
                    config.content_type_label,
            )
            return queryset

        filterset_class = build_custom_field_filterset(model_class, cf_columns)
        if filterset_class is None:
            logger.info(
                    "table_config: no custom field filters applied for table '%s' (filterset_class is None)",
                    table_name,
            )
            return queryset

        filterset = filterset_class(
            data=request.query_params,
            queryset=queryset,
            request=request,
        )
        if filterset.is_valid():
            # print the generated SQL for debugging cf filters:
            logger.debug("table_config: CustomFieldFilterBackend SQL: %s", filterset.qs.query)
            return filterset.qs
        logger.debug(
            "table_config: CustomFieldFilterBackend filterset errors: %s",
            filterset.errors,
        )
        return queryset
