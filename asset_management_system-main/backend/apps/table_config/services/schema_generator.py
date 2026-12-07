"""
Schema Generator Service.

``generate_table_schema`` is the single entry point used by ``TableSchemaView``.

It:
  1. Fetches the static TableConfig from the registry.
  2. Deep-copies the column list so the singleton is never mutated.
  3. Loads the user's UserTablePreference delta (if any).
  4. Merges visible / order / width overrides onto each column.
  5. Injects tenant-scoped custom field columns (from CustomFieldDefinition).
  6. Re-sorts columns by their (possibly overridden) order.
  7. Resolves the content_type id from Django's ContentType framework.
  8. Returns a plain dict matching the agreed table config JSON schema.
"""
from __future__ import annotations

import copy
import logging
from typing import Optional

from django.contrib.contenttypes.models import ContentType
from rest_framework.exceptions import NotFound

from apps.table_config.registry import registry

logger = logging.getLogger(__name__)

# Maps CFFieldType value → (cell_type, filter_type, default_operators)
# Operators can be empty for choice types (json_select / json_multiselect)
# because filtering is always done via an "in" lookup driven by the async
# datasource — no explicit operator selector is needed in the filter UI.
_CF_FIELD_TYPE_MAP: dict[str, tuple[str, str, list]] = {
    "textbox":        ("textbox", "json_text",        ["icontains"]),
    "multiline_text": ("textbox", "json_text",        ["icontains"]),
    "email":          ("textbox", "json_text",        ["icontains"]),
    "numeric":        ("number",  "json_number",      ["exact", "gte", "lte"]),
    "decimal":        ("number",  "json_number",      ["exact", "gte", "lte"]),
    "date":           ("date",    "json_date",        ["exact", "gte", "lte"]),
    "choices":        ("textbox", "json_select",      []),
    "multi_choices":  ("textbox", "json_multiselect", []),
}


def generate_table_schema(
    table_name: str, user, platform: str = "web", view_name: str = "default"
) -> dict:
    """
    Build and return the full table config JSON for *table_name*.

    Parameters
    ----------
    table_name : str
        The slug registered with the TableConfigRegistry (e.g. ``"asset"``).
    user :
        The authenticated request user (``request.user``).
    platform : str
        Client platform — ``"web"`` (default) or ``"mobile"``.  Determines
        which ``UserTablePreference`` row to load for delta merging.
    view_name : str
        Named view slot to load, e.g. ``"default"``, ``"By Location"``.
        Defaults to ``"default"`` so all existing callers are unaffected.

    Tenant isolation is handled automatically by ``CompanyManager`` on
    ``UserTablePreference`` — no explicit company_id needed.
    """
    config = registry.get(table_name)
    if config is None:
        raise NotFound(f"No table configuration registered for '{table_name}'.")

    # Deep-copy so merging overrides never mutates the singleton registry.
    columns = copy.deepcopy(config.columns)

    # Load the user's saved preference delta (may be None).
    preference = _get_preference(
        user=user, table_name=table_name, platform=platform, view_name=view_name
    )
    prefs_delta: dict = preference.preferences if preference else {}

    # Merge delta onto matching columns.
    for col in columns:
        override = prefs_delta.get(col.key, {})
        if "visible" in override:
            col.visible = override["visible"]
        if "order" in override:
            col.order = override["order"]
        if "width" in override:
            col.width = override["width"]

    # Inject tenant-scoped custom field columns (Layer 3).
    if config.content_type_label:
        cf_columns = _inject_custom_fields(
            content_type_label=config.content_type_label,
            existing_columns=columns,
            prefs_delta=prefs_delta,
        )
        columns.extend(cf_columns)

    # Inject depth-1 FK custom field columns (opt-in via extra_cf_injections).
    for spec in config.extra_cf_injections:
        fk_cf_columns = _inject_custom_fields(
            content_type_label=spec["content_type_label"],
            existing_columns=columns,
            prefs_delta=prefs_delta,
            orm_prefix=spec.get("orm_prefix", ""),
            key_prefix=spec.get("key_prefix", ""),
        )
        columns.extend(fk_cf_columns)

    # Re-sort by (possibly overridden) order.
    columns.sort(key=lambda c: c.order)

    content_type_id = _resolve_content_type_id(config.content_type_label)

    return {
        "name": config.name,
        "label": config.label,
        "pagination": config.pagination,
        "page_size": config.page_size,
        "enable_multi_filter": config.enable_multi_filter,
        "content_type": content_type_id,
        "updated_at": preference.updated_at.isoformat() if preference else None,
        "columns": [_column_to_dict(col) for col in columns],
    }


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _get_preference(user, table_name: str, platform: str = "web", view_name: str = "default"):
    """Return the UserTablePreference for this user/table/platform/view_name, or None.
    CompanyManager scopes the queryset to the current tenant automatically.
    """
    from apps.table_config.models import UserTablePreference

    return (
        UserTablePreference.objects
        .filter(user=user, table_name=table_name, platform=platform, view_name=view_name)
        .first()
    )


def _resolve_content_type_id(content_type_label: str) -> Optional[int]:
    """
    Resolve ``"app_label.model_name"`` → ContentType pk.
    Returns None and logs a warning on failure rather than raising.
    """
    try:
        app_label, model_name = content_type_label.split(".", 1)
        ct = ContentType.objects.get_by_natural_key(app_label, model_name)
        return ct.pk
    except Exception:
        logger.warning(
            "table_config: could not resolve ContentType for label '%s'",
            content_type_label,
        )
        return None


def _inject_custom_fields(
    content_type_label: str,
    existing_columns: list,
    prefs_delta: dict,
    orm_prefix: str = "",
    key_prefix: str = "",
) -> list:
    """
    Synthesise ColumnConfig-like objects for custom fields defined in
    ``CustomFieldDefinition`` for the current company.

    Returns a (possibly empty) list of objects that can be serialised by
    ``_column_to_dict``.  They are appended to *existing_columns* externally;
    this function does not mutate *existing_columns*.

    Custom field columns use ``relation_type="annotation"`` so that
    ``RuntimeDjangoFilterBackend`` never tries to apply .distinct() for them.
    """
    from apps.custom_forms.models import CustomFieldDefinition

    try:
        app_label, model_name = content_type_label.split(".", 1)
        ct = ContentType.objects.get_by_natural_key(app_label, model_name)
    except Exception:
        return []

    # CompanyManager automatically scopes to the current tenant.
    defs = (
        CustomFieldDefinition.objects
        .filter(content_type=ct, is_hidden=False)
        .select_related("list_master")
        .order_by("order")
    )

    # Start ordering after the last existing column.
    next_order = (max((c.order for c in existing_columns), default=0) + 10) if existing_columns else 10

    result = []
    for definition in defs:
        slug       = definition.slug
        field_type = definition.field_type  # CFFieldType value string
        mapping    = _CF_FIELD_TYPE_MAP.get(field_type)
        if mapping is None:
            logger.warning(
                "table_config: unknown CFFieldType '%s' for slug '%s'",
                field_type, slug,
            )
            continue

        cell_type, filter_type, default_ops = mapping

        # filter_config: operators always present; choice types use an async
        # api_datasource matching the FK filter_config schema so the frontend
        # renders the same async-select widget for both FK and CF dropdowns.
        # `multiple` is True for multi_choices, False for single choices.
        filter_config: Optional[dict] = None
        if default_ops:
            filter_config = {"operators": default_ops}
        if field_type in ("choices", "multi_choices") and definition.list_master:
            filter_config = {
                **(filter_config or {}),
                "multiple": field_type == "multi_choices",
                "async": True,
                "api_datasource": f"/api/v1/custom-forms/list-masters/{definition.list_master.id}/options/dropdown/",
                "label_key": "label",
                "value_key": "id",
            }

        # Custom field sort: disabled for multi-value fields.
        sort_key = "" if field_type == "multi_choices" else f"{orm_prefix}custom_fields__{slug}"

        key        = f"{key_prefix}custom_fields_detail.{slug}"
        filter_key = f"{orm_prefix}custom_fields__{slug}"
        order      = next_order
        next_order += 10

        # Apply user-preference overrides (visible/order/width).
        visible = True    # custom fields visible by default
        width   = 180
        override = prefs_delta.get(key, {})
        if "visible" in override:
            visible = override["visible"]
        if "order" in override:
            order = override["order"]
        if "width" in override:
            width = override["width"]

        # Create a simple namespace so _column_to_dict works uniformly.
        col = _CustomFieldColumn(
            key=key,
            label=definition.label,
            order=order,
            cell_type=cell_type,
            sort_key=sort_key,
            filter_key=filter_key,
            filter_type=filter_type,
            filter_config=filter_config,
            visible=visible,
            width=width,
            relation_type="annotation",
            is_mandatory=definition.is_mandatory,
            hint_text=definition.hint_text or "",
        )
        result.append(col)

    return result


def _get_cf_column_dicts(content_type_label: str) -> list[dict]:
    """
    Return custom field column dicts for the current company, suitable for
    ``build_custom_field_filterset``.  Called by ``CustomFieldFilterBackend``.
    """
    cf_objects = _inject_custom_fields(
        content_type_label=content_type_label,
        existing_columns=[],
        prefs_delta={},
    )
    return [_column_to_dict(col) for col in cf_objects]


class _CustomFieldColumn:
    """
    Lightweight data-transfer object for a single custom-field column.

    Accepted by ``_column_to_dict`` alongside ``ColumnConfig`` dataclasses so
    that static and dynamic columns can be serialised by the same function.
    Carries two extra attributes not present on ``ColumnConfig``:

    - ``is_mandatory`` — whether the custom field is required on the form.
    - ``hint_text``    — optional helper text displayed below the input.
    """
    __slots__ = (
        "key", "label", "order", "cell_type", "sort_key", "filter_key",
        "filter_type", "filter_config", "visible", "width", "relation_type",
        "is_mandatory", "hint_text",
    )

    def __init__(self, **kwargs):
        """Accept keyword arguments matching ``__slots__`` and set each as an attribute."""
        for k, v in kwargs.items():
            setattr(self, k, v)


def _column_to_dict(col) -> dict:
    """
    Serialise a column object to a plain dict for the schema JSON response.

    Accepts both ``ColumnConfig`` dataclass instances and ``_CustomFieldColumn``
    objects.  ``filter_config`` is only included when it is not ``None``.
    ``hint_text`` and ``is_mandatory`` are included only when present (they are
    custom-field-specific attributes absent on plain ``ColumnConfig``).
    """
    data = {
        "key": col.key,
        "label": col.label,
        "visible": col.visible,
        "order": col.order,
        "width": col.width,
        "cell_type": col.cell_type,
        "sort_key": col.sort_key,
        "filter_key": col.filter_key,
        "filter_type": col.filter_type,
        "relation_type": getattr(col, "relation_type", "direct"),
    }
    if col.filter_config is not None:
        data["filter_config"] = col.filter_config
    # Extra metadata for custom field columns (no-op for ColumnConfig).
    hint = getattr(col, "hint_text", None)
    if hint:
        data["hint_text"] = hint
    is_mandatory = getattr(col, "is_mandatory", None)
    if is_mandatory is not None:
        data["is_mandatory"] = is_mandatory
    return data
