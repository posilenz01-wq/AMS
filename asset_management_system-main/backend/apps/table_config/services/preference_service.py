"""
PreferenceService: owns all mutation and read logic for UserTablePreference.

Public API
----------
get_preference(user, table_name, platform)
    Fetch existing row or return None.

get_merged_operation(user, table_name, platform, operation)
    Return a flat {col_key: effective_value} dict for *operation* across all
    static columns, merging the saved delta onto the registry defaults.

apply_single_field(user, table_name, platform, operation, field_key, value)
    Set one column's override for *operation*.  For "order", siblings are
    atomically renumbered (single DB write).

apply_bulk(user, table_name, platform, operation, values_dict)
    Set multiple columns' overrides for *operation* in one DB write.
    For "order", a single atomic reorder is performed.

reset_preference(user, table_name, platform)
    Delete the preference row for this (user, table_name, platform) tuple.
    Returns the count of deleted rows.
"""
from __future__ import annotations

import logging
from typing import Any

from rest_framework.exceptions import NotFound, ValidationError

from apps.table_config.registry import registry

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

VALID_OPERATIONS: frozenset[str] = frozenset({"visibility", "width", "order"})

# Maps operation name → ColumnConfig attribute name / delta key
OPERATION_TO_KEY: dict[str, str] = {
    "visibility": "visible",
    "width": "width",
    "order": "order",
}

# Expected Python type per operation
OPERATION_VALUE_TYPE: dict[str, type] = {
    "visibility": bool,
    "width": int,
    "order": int,
}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def get_preference(user, table_name: str, platform: str, view_name: str = "default"):
    """Return UserTablePreference for (user, table_name, platform, view_name), or None."""
    from apps.table_config.models import UserTablePreference

    return (
        UserTablePreference.objects
        .filter(user=user, table_name=table_name, platform=platform, view_name=view_name)
        .first()
    )


def get_merged_operation(
    user, table_name: str, platform: str, operation: str, view_name: str = "default"
) -> dict:
    """
    Return a flat {col_key: effective_value} projection for *operation*.

    Merges the static registry defaults with the user's saved delta so every
    column is represented — not just the ones the user has overridden.

    Note: custom-field columns (keys starting with ``cf_``) are omitted here
    because they are resolved at runtime from CustomFieldDefinition; use
    GET /schema/ to include them.
    """
    _validate_operation(operation)

    config = registry.get(table_name)
    if config is None:
        raise NotFound(f"No table configuration registered for '{table_name}'.")

    pref = get_preference(user, table_name, platform, view_name=view_name)
    delta: dict = pref.preferences if pref else {}

    op_key = OPERATION_TO_KEY[operation]

    result: dict = {}
    for col in config.columns:
        effective = delta.get(col.key, {}).get(op_key, getattr(col, op_key))
        result[col.key] = effective

    return result


def apply_single_field(
    user,
    table_name: str,
    platform: str,
    operation: str,
    field_key: str,
    value: Any,
    view_name: str = "default",
):
    """
    Set a single column's override for *operation*.

    For ``order``, all siblings are renumbered (atomic, single save).
    For ``visibility`` / ``width``, only the targeted column entry is touched.
    """
    _validate_operation(operation)
    _validate_field(table_name, field_key)
    _validate_value(operation, value)

    pref = _get_or_create_preference(user, table_name, platform, view_name=view_name)

    if operation == "order":
        pref.preferences = _compute_reorder(
            pref.preferences, table_name, field_key, value
        )
    else:
        op_key = OPERATION_TO_KEY[operation]
        col_prefs = dict(pref.preferences.get(field_key, {}))
        col_prefs[op_key] = value
        pref.preferences = {**pref.preferences, field_key: col_prefs}

    pref.save()
    return pref


def apply_bulk(
    user,
    table_name: str,
    platform: str,
    operation: str,
    values_dict: dict,
    view_name: str = "default",
):
    """
    Set overrides for *operation* across multiple columns in one DB write.

    ``values_dict`` format: ``{col_key: <typed_value>, ...}``

    For ``order``, positions are applied sequentially in ascending order so
    the final sequence is consistent; only one DB save is performed.
    """
    if not isinstance(values_dict, dict):
        raise ValidationError("Request body must be a JSON object {col_key: value}.")

    _validate_operation(operation)
    for field_key, value in values_dict.items():
        _validate_field(table_name, field_key)
        _validate_value(operation, value)

    pref = _get_or_create_preference(user, table_name, platform, view_name=view_name)

    if operation == "order":
        current_prefs = dict(pref.preferences)
        # Apply positions ascending so earlier placements don't clobber later ones
        for field_key, new_pos in sorted(values_dict.items(), key=lambda x: x[1]):
            current_prefs = _compute_reorder(current_prefs, table_name, field_key, new_pos)
        pref.preferences = current_prefs
    else:
        op_key = OPERATION_TO_KEY[operation]
        new_prefs = dict(pref.preferences)
        for field_key, value in values_dict.items():
            col_prefs = dict(new_prefs.get(field_key, {}))
            col_prefs[op_key] = value
            new_prefs[field_key] = col_prefs
        pref.preferences = new_prefs

    pref.save()
    return pref


def reset_preference(user, table_name: str, platform: str, view_name: str = "default") -> int:
    """Delete the preference row for this view.  Returns number of rows deleted (0 or 1)."""
    from apps.table_config.models import UserTablePreference

    deleted_count, _ = (
        UserTablePreference.objects
        .filter(user=user, table_name=table_name, platform=platform, view_name=view_name)
        .delete()
    )
    return deleted_count


def list_views(user, table_name: str, platform: str) -> list[str]:
    """
    Return a list of all saved view names for this user / table / platform.

    The result always contains at least ``"default"`` if any preference row
    exists.  If no rows exist the list is empty (the frontend treats an empty
    list as "only the implicit default exists").
    """
    from apps.table_config.models import UserTablePreference

    return list(
        UserTablePreference.objects
        .filter(user=user, table_name=table_name, platform=platform)
        .values_list("view_name", flat=True)
        .order_by("view_name")
    )


def clone_view(
    user,
    table_name: str,
    platform: str,
    source_view: str,
    target_view: str,
):
    """
    Clone the preference delta from *source_view* into a new *target_view* row.

    Rules
    -----
    - *target_view* must be a non-empty string and must not equal ``"default"``.
    - *target_view* must not already exist for this user / table / platform.
    - If *source_view* has no saved row the clone starts with an empty delta
      (all column defaults).

    Returns the newly created ``UserTablePreference`` row.
    """
    from apps.table_config.models import UserTablePreference

    target_view = (target_view or "").strip()
    if not target_view:
        raise ValidationError({"target_view": "View name must not be empty."})
    if target_view == "default":
        raise ValidationError(
            {"target_view": "'default' is a reserved view name and cannot be used as a clone target."}
        )

    # Guard: target must not already exist.
    already_exists = UserTablePreference.objects.filter(
        user=user,
        table_name=table_name,
        platform=platform,
        view_name=target_view,
    ).exists()
    if already_exists:
        raise ValidationError(
            {"target_view": f"A view named '{target_view}' already exists for this table."}
        )

    # Copy source preferences (empty dict if source row doesn't exist).
    source_pref = get_preference(user, table_name, platform, view_name=source_view)
    source_delta = dict(source_pref.preferences) if source_pref else {}

    new_pref = UserTablePreference.objects.create(
        user=user,
        table_name=table_name,
        platform=platform,
        view_name=target_view,
        preferences=source_delta,
    )
    return new_pref


def delete_view(user, table_name: str, platform: str, view_name: str) -> int:
    """
    Delete a named view preference row.

    Raises ``ValidationError`` if *view_name* is ``"default"`` (the base view
    is never deletable).
    Raises ``NotFound`` if the row does not exist.

    Returns the count of deleted rows (always 1 on success).
    """
    from apps.table_config.models import UserTablePreference

    if view_name == "default":
        raise ValidationError(
            {"view_name": "The 'default' view cannot be deleted."}
        )

    deleted_count, _ = (
        UserTablePreference.objects
        .filter(user=user, table_name=table_name, platform=platform, view_name=view_name)
        .delete()
    )
    if not deleted_count:
        raise NotFound(
            f"No saved view '{view_name}' found for table '{table_name}'."
        )
    return deleted_count


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _get_or_create_preference(user, table_name: str, platform: str, view_name: str = "default"):
    """Upsert a bare preference row (empty delta) and return it."""
    from apps.table_config.models import UserTablePreference

    pref, _ = UserTablePreference.objects.get_or_create(
        user=user,
        table_name=table_name,
        platform=platform,
        view_name=view_name,
        defaults={"preferences": {}},
    )
    return pref


def _validate_operation(operation: str) -> None:
    if operation not in VALID_OPERATIONS:
        raise ValidationError(
            f"Invalid operation '{operation}'. "
            f"Allowed: {sorted(VALID_OPERATIONS)}."
        )


def _validate_field(table_name: str, field_key: str) -> None:
    """
    Confirm *field_key* is a known static column for *table_name*.

    Custom-field keys (prefixed ``cf_``) are accepted without registry
    validation because they are resolved dynamically at runtime.
    """
    if field_key.startswith("cf_"):
        return

    config = registry.get(table_name)
    if config is None:
        raise NotFound(f"No table configuration registered for '{table_name}'.")

    known_keys = {col.key for col in config.columns}
    if field_key not in known_keys:
        raise ValidationError(
            f"Unknown field '{field_key}' for table '{table_name}'."
        )


def _validate_value(operation: str, value: Any) -> None:
    """Type-check *value* against the expected type for *operation*."""
    if operation in {"width", "order"}:
        # bool is a subclass of int in Python — reject it explicitly
        if not isinstance(value, int) or isinstance(value, bool):
            raise ValidationError(
                f"Value for '{operation}' must be an integer, "
                f"got {type(value).__name__}."
            )
    elif operation == "visibility":
        if not isinstance(value, bool):
            raise ValidationError(
                f"Value for 'visibility' must be a boolean (true/false), "
                f"got {type(value).__name__}."
            )


def _compute_reorder(
    current_prefs: dict,
    table_name: str,
    field_key: str,
    new_position: int,
) -> dict:
    """
    Compute a new preferences dict after moving *field_key* to *new_position*.

    Steps
    -----
    1. Build the effective sorted column order (static defaults + current delta).
    2. Remove *field_key* from its current slot.
    3. Clamp *new_position* to valid range and insert there.
    4. Renumber all positions 0..N-1.
    5. Write back only positions that differ from the static default
       (minimal delta — avoids storing redundant overrides).

    Does **not** call ``save()`` — callers are responsible for persistence.
    """
    config = registry.get(table_name)
    columns = config.columns

    # Build effective order list, sorted by current effective position
    effective: list[tuple[str, int]] = []
    for col in columns:
        order = current_prefs.get(col.key, {}).get("order", col.order)
        effective.append((col.key, order))
    effective.sort(key=lambda x: x[1])

    keys_in_order = [k for k, _ in effective]

    if field_key in keys_in_order:
        keys_in_order.remove(field_key)

    new_position = max(0, min(new_position, len(keys_in_order)))
    keys_in_order.insert(new_position, field_key)

    # Static order map for minimal-delta comparison
    static_order = {col.key: col.order for col in columns}

    new_prefs = dict(current_prefs)
    for idx, key in enumerate(keys_in_order):
        col_prefs = dict(new_prefs.get(key, {}))
        if idx != static_order.get(key):
            col_prefs["order"] = idx
        else:
            col_prefs.pop("order", None)

        if col_prefs:
            new_prefs[key] = col_prefs
        else:
            new_prefs.pop(key, None)

    return new_prefs
