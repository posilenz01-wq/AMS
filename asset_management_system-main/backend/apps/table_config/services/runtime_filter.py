"""
Runtime FilterSet builder for the table_config system.

Builds a django-filter FilterSet class per table_name from the registry at
first use, then caches it for the lifetime of the process.  The registry is
read-only after startup so the cache never needs invalidation.

Public API
----------
get_cached_filterset(table_name)      -> FilterSet subclass or None
get_cached_ordering_fields(table_name) -> list[str]

Filter param conventions (cf=true path)
-----------------------------------------
text     single fixed operator from config:
           ?{filter_key}__{op}=value
           e.g.  ?asset_name__icontains=laptop
           e.g.  ?rfid_epc_id__exact=ABC123

number   one filter per declared operator, any combination per request:
           ?{filter_key}__{op}=value
           e.g.  ?purchase_value__gte=1000&purchase_value__lte=5000

date     same as number:
           ?{filter_key}__{op}=value
           e.g.  ?purchase_date__gte=2024-01-01&purchase_date__lte=2024-12-31

boolean  always exact, no operator suffix:
           ?{filter_key}=true

fk/tree  always IN, comma-separated UUIDs, no operator suffix:
           ?{filter_key}=uuid1,uuid2

o2o      same param rules as direct fields; filter_key is the full ORM path
           e.g.  ?financial_info__depreciation_rate__gte=5

o2m      same param rules as direct fields; RuntimeDjangoFilterBackend
           auto-applies .distinct() when any o2m filter_key appears.
           sort_key must be "" on o2m columns.

annotation same param rules as the declared filter_type; the view must
           annotate the queryset before the filter backend runs.
"""
from __future__ import annotations

import logging
from typing import Optional

import django_filters
from django import forms as _forms
from django_filters import rest_framework as drf_filters


class _JsonNumberFilter(django_filters.Filter):
    """
    A NumberFilter variant that coerces input to ``float`` instead of
    ``Decimal``.

    Django's built-in ``NumberFilter`` uses ``DecimalField``, which produces
    ``Decimal`` objects.  When a ``Decimal`` is passed to a JSONField key-
    transform lookup, Django's ``KeyTransformExact.process_rhs`` serialises
    it via ``DjangoJSONEncoder``, which converts ``Decimal`` → ``str`` (e.g.
    ``Decimal("5")`` → ``"5"``).  ``json.dumps("5")`` then produces the JSON
    *string* ``'"5"'` rather than the JSON *number* ``'5'``.

    A PostgreSQL JSONB equality check between the stored number ``5`` and
    the JSON string ``"5"`` always returns false.

    Using ``FloatField`` produces a native Python ``float``, so
    ``json.dumps(5.0)`` → ``'5.0'`` (a proper JSON number), and PostgreSQL
    JSONB correctly equates ``5`` with ``5.0`` via numeric comparison.
    """
    field_class = _forms.FloatField

from apps.table_config.registry import registry

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Module-level caches — populated lazily, never invalidated.
# ---------------------------------------------------------------------------

_FILTERSET_CACHE: dict[str, type] = {}
_ORDERING_CACHE: dict[str, list[str]] = {}


# ---------------------------------------------------------------------------
# Public functions
# ---------------------------------------------------------------------------

def get_cached_filterset(table_name: str) -> Optional[type]:
    """
    Return the FilterSet class for *table_name*, building it on first call.
    Returns ``None`` if *table_name* is not registered in the registry.
    """
    if table_name not in _FILTERSET_CACHE:
        built = _build_filterset(table_name)
        if built is None:
            return None
        _FILTERSET_CACHE[table_name] = built
    return _FILTERSET_CACHE[table_name]


def get_cached_ordering_fields(table_name: str) -> list[str]:
    """
    Return the valid sort_key values for *table_name*.

    O2M columns are excluded — sorting across a 1:M join produces
    duplicate rows. Empty sort_key values are also excluded.
    Returns ``[]`` if *table_name* is not registered.
    """
    if table_name not in _ORDERING_CACHE:
        config = registry.get(table_name)
        if config is None:
            _ORDERING_CACHE[table_name] = []
        else:
            _ORDERING_CACHE[table_name] = [
                col.sort_key
                for col in config.columns
                if col.sort_key and getattr(col, "relation_type", "direct") != "o2m"
            ]
    return _ORDERING_CACHE[table_name]


# ---------------------------------------------------------------------------
# Internal builder
# ---------------------------------------------------------------------------

def _build_filterset(table_name: str) -> Optional[type]:
    """
    Build and return a new FilterSet subclass from the registry config.

    One filter field per (filter_key, operator) pair is registered on the
    returned class.  The class is suitable for use with DjangoFilterBackend.
    """
    config = registry.get(table_name)
    if config is None:
        logger.warning("table_config: no config registered for '%s'", table_name)
        return None

    # Resolve the root model from content_type_label ("app_label.model_name").
    try:
        app_label, model_name = config.content_type_label.split(".", 1)
        from django.apps import apps as django_apps
        model_class = django_apps.get_model(app_label, model_name)
    except Exception:
        logger.warning(
            "table_config: could not resolve model for content_type_label '%s'",
            config.content_type_label,
        )
        return None

    filter_fields: dict = {}
    meta_field_names: list[str] = []

    for col in config.columns:
        if not col.filter_key:
            continue

        filter_type = col.filter_type
        filter_config = col.filter_config or {}
        filter_key = col.filter_key
        operators = filter_config.get("operators", [])

        if filter_type == "boolean":
            # No operator — always an exact BooleanFilter.
            filter_fields[filter_key] = django_filters.BooleanFilter(
                field_name=filter_key,
            )
            meta_field_names.append(filter_key)

        elif filter_type in ("select", "tree"):
            # FK / tree — IN lookup on <filter_key>__id; comma-separated values.
            fk_field_name = f"{filter_key}__id"
            filter_fields[filter_key] = drf_filters.BaseInFilter(
                field_name=fk_field_name,
                lookup_expr="in",
            )
            meta_field_names.append(filter_key)

        elif filter_type == "select_choice":
            # Static choice select (CharField with choices) — filter directly on
            # the field value, no __id suffix (which is invalid for non-FK fields).
            CharInFilter = type(
                "CharInFilter",
                (django_filters.BaseInFilter, django_filters.CharFilter),
                {},
            )
            filter_fields[filter_key] = CharInFilter(
                field_name=filter_key,
                lookup_expr="in",
            )
            meta_field_names.append(filter_key)

        elif filter_type == "text":
            # Single fixed operator declared in filter_config.operators[0].
            # Default to "icontains" if none declared.
            op = operators[0] if operators else "icontains"
            param_key = f"{filter_key}__{op}"
            filter_fields[param_key] = django_filters.CharFilter(
                field_name=filter_key,
                lookup_expr=op,
            )
            meta_field_names.append(param_key)

        elif filter_type == "number":
            # One NumberFilter per declared operator.
            for op in operators:
                param_key = f"{filter_key}__{op}"
                filter_fields[param_key] = django_filters.NumberFilter(
                    field_name=filter_key,
                    lookup_expr=op,
                )
                meta_field_names.append(param_key)

        elif filter_type == "date":
            # One DateFilter per declared operator.
            for op in operators:
                param_key = f"{filter_key}__{op}"
                filter_fields[param_key] = django_filters.DateFilter(
                    field_name=filter_key,
                    lookup_expr=op,
                )
                meta_field_names.append(param_key)

    Meta = type("Meta", (), {"model": model_class, "fields": meta_field_names})
    filter_fields["Meta"] = Meta

    filterset_class = type(
        f"{table_name.capitalize()}RuntimeFilterSet",
        (django_filters.FilterSet,),
        filter_fields,
    )

    logger.debug(
        "table_config: built RuntimeFilterSet for '%s' with %d filter params",
        table_name,
        len(meta_field_names),
    )
    return filterset_class


# ---------------------------------------------------------------------------
# Custom-field (JSONField) filterset — built per-request, not cached
# ---------------------------------------------------------------------------

def build_custom_field_filterset(model_class, cf_column_dicts: list):
    """
    Build a FilterSet class for custom field columns backed by a JSONField.

    *cf_column_dicts* is a list of plain column dicts as returned by
    ``_inject_custom_fields`` in schema_generator.  Each dict has at minimum:
        filter_key  — e.g. ``"custom_fields__my_slug"``
        filter_type — one of json_text | json_number | json_date |
                      json_select | json_multiselect
        filter_config (optional) — {"operators": [...]}

    Returns a FilterSet subclass or ``None`` if no columns are filterable.

    Note: custom field filtersets are NOT put into ``_FILTERSET_CACHE``
    because they are tenant-scoped and change at runtime.
    """
    filter_fields: dict = {}
    meta_field_names: list[str] = []

    for col in cf_column_dicts:
        filter_type = col.get("filter_type", "")
        filter_key  = col.get("filter_key", "")
        filter_cfg  = col.get("filter_config") or {}
        operators   = filter_cfg.get("operators", [])

        if not filter_key or not filter_type:
            continue

        if filter_type == "json_text":
            for op in operators or ["icontains"]:
                param_key = f"{filter_key}__{op}"
                filter_fields[param_key] = django_filters.CharFilter(
                    field_name=filter_key,
                    lookup_expr=op,
                )
                meta_field_names.append(param_key)

        elif filter_type == "json_number":
            for op in operators or ["exact", "gte", "lte"]:
                param_key = f"{filter_key}__{op}"
                # Use _JsonNumberFilter (float-based) instead of NumberFilter
                # (Decimal-based) so that Django's KeyTransformExact serialises
                # the comparison value as a JSON number ('5.0') rather than a
                # JSON string ('"5"').  PostgreSQL JSONB equates 5 == 5.0.
                filter_fields[param_key] = _JsonNumberFilter(
                    field_name=filter_key,
                    lookup_expr=op,
                )
                meta_field_names.append(param_key)

        elif filter_type == "json_date":
            for op in operators or ["exact", "gte", "lte"]:
                param_key = f"{filter_key}__{op}"
                filter_fields[param_key] = django_filters.DateFilter(
                    field_name=filter_key,
                    lookup_expr=op,
                )
                meta_field_names.append(param_key)

        elif filter_type == "json_select":
            # Values arrive as CSV (?field=a,b,c); BaseInFilter splits on comma
            # and issues __in lookup — consistent with json_multiselect behaviour.
            CharInFilter = type(
                "CharInFilter",
                (django_filters.BaseInFilter, django_filters.CharFilter),
                {},
            )
            filter_fields[filter_key] = CharInFilter(
                field_name=filter_key,
                lookup_expr="in",
            )
            meta_field_names.append(filter_key)

        elif filter_type == "json_multiselect":
            # Values arrive as CSV (?field=a,b,c). Unlike json_select, the
            # stored value here is a JSON ARRAY of selected option UUIDs, not
            # a scalar — so __in (which tests whether the WHOLE array equals
            # one of the given values) never matches. has_any_keys (Postgres
            # `?|`) tests array-element overlap: true if the stored array
            # contains ANY of the given UUIDs — the OR semantics a
            # multi-select filter needs, matching the FK/tree convention
            # above (this is the fix for that intent, applied correctly for
            # an array-valued field instead of a scalar one).
            CharAnyKeysFilter = type(
                "CharAnyKeysFilter",
                (django_filters.BaseInFilter, django_filters.CharFilter),
                {},
            )
            filter_fields[filter_key] = CharAnyKeysFilter(
                field_name=filter_key,
                lookup_expr="has_any_keys",
            )
            meta_field_names.append(filter_key)

    if not filter_fields:
        return None

    Meta = type("Meta", (), {"model": model_class, "fields": meta_field_names})
    filter_fields["Meta"] = Meta

    return type(
        "CustomFieldRuntimeFilterSet",
        (django_filters.FilterSet,),
        filter_fields,
    )
