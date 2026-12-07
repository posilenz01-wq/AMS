"""
Service for enforcing ``ApprovalLevel.modifiable_fields`` on approver edits.

Each ApprovalLevel may declare which top-level fields of ``form_data`` an
approver at that level is allowed to change. This service diffs the proposed
new form_data against the current one and raises if a non-allowed field was
touched.

Sentinel values
---------------
- ``None`` or ``[]`` → no fields modifiable; any change is rejected.
- ``["*"]``          → all fields modifiable; check is skipped.
- otherwise          → only the listed top-level keys may differ.
"""

import logging
from rest_framework.exceptions import PermissionDenied

logger = logging.getLogger(__name__)


class ModifiableFieldsService:
    """Diff form_data and enforce ApprovalLevel.modifiable_fields."""

    WILDCARD = "*"

    @classmethod
    def assert_only_modifiable_changed(
        cls,
        old_form_data: dict,
        new_form_data: dict,
        approval_level,
    ) -> list:
        """
        Diff *old_form_data* vs *new_form_data* and verify every changed
        top-level key is listed in ``approval_level.modifiable_fields``.

        Returns:
            list[str]: the names of changed top-level fields.

        Raises:
            PermissionDenied: if any disallowed field was modified, or if
                the approval level forbids edits entirely.
        """
        old_form_data = old_form_data or {}
        new_form_data = new_form_data or {}

        changed_fields = cls._changed_top_level_keys(old_form_data, new_form_data)

        if not changed_fields:
            return []

        modifiable = approval_level.modifiable_fields if approval_level else None

        if modifiable and cls.WILDCARD in modifiable:
            return changed_fields

        if not modifiable:
            raise PermissionDenied(
                f"Editing form data is not permitted at this approval level. "
                f"Attempted to change: {changed_fields}."
            )

        allowed = set(modifiable)
        disallowed = [f for f in changed_fields if f not in allowed]
        if disallowed:
            raise PermissionDenied(
                f"Fields not permitted at this approval level: {disallowed}. "
                f"Allowed: {sorted(allowed)}."
            )

        return changed_fields

    @classmethod
    def _changed_top_level_keys(cls, old: dict, new: dict) -> list:
        """Return the set of top-level keys that differ between *old* and *new*."""
        keys = set(old.keys()) | set(new.keys())
        return sorted(k for k in keys if old.get(k) != new.get(k))
