"""
Report Data Mapper.

Converts a list of serialised report rows (dicts) into a flat export-ready
array where:

  * Each row is projected to only the visible columns defined by the user's
    saved grid preferences (supplied as ``visible_columns``).
  * Column header keys in the output are the **human-readable labels** from
    the schema (e.g. ``"Asset Tag"``), not the machine keys (e.g.
    ``"asset_tag"``).  This means the exported file headers match exactly
    what the user sees on screen.
  * Dot-path keys (e.g. ``"custom_fields_detail.purchase_year"``) are
    resolved by traversing nested dicts, so custom field values land in the
    right column.
  * CHOICES values (``{"id": "…", "label": "…"}``) are unwrapped to the
    human label string.
  * MULTI_CHOICES values (``[{"id": "…", "label": "…"}, …]``) are joined
    as a comma-separated label string.
  * All other complex types (plain dicts, lists) are JSON-serialised as a
    fallback via ``CSVDataFlattener``.

Usage
-----
::

    from apps.reporting.services.data_mapper import ReportDataMapper

    flat_rows = ReportDataMapper.map_for_export(all_data, visible_columns)
    # flat_rows → [{"Asset Tag": "AT-001", "Purchase Year": "2023", …}, …]

Integration
-----------
Called from ``generic_report_export_task`` in
``apps/reporting/generic_tasks.py`` after serialization and before the
``ReportExportService`` call.  It replaces the earlier inline projection
that used raw machine keys as headers.
"""
from __future__ import annotations

import json
import logging
from typing import Any

from django.core.serializers.json import DjangoJSONEncoder

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Value normalisation helpers
# ---------------------------------------------------------------------------

def _resolve_dotpath(row: dict, key: str) -> Any:
    """
    Resolve a potentially dot-separated key path against *row*.

    Examples
    --------
    ``"asset_tag"``                         → ``row["asset_tag"]``
    ``"custom_fields_detail.purchase_year"``→ ``row["custom_fields_detail"]["purchase_year"]``

    Returns ``None`` if any segment is missing or the intermediate value is
    not a dict.
    """
    parts = key.split(".", 1)
    value = row.get(parts[0])
    if len(parts) == 1:
        return value
    if not isinstance(value, dict):
        return None
    return value.get(parts[1])


def _extract_display_value(value: Any) -> Any:
    """
    Normalise *value* into a display-friendly form for export.

    Rules
    -----
    * ``None`` → ``""``
    * Dict with ``"label"`` key (CHOICES) → the label string (or ``""`` if
      the label is itself None).
    * List of dicts (MULTI_CHOICES) → comma-separated label strings.
    * List of non-dicts → comma-separated string representation.
    * Other dict or complex list → compact JSON string.
    * Primitive (str, int, float, bool, …) → returned as-is.
    """
    if value is None:
        return ""

    # CHOICES: {"id": "…", "label": "Blue"}
    if isinstance(value, dict):
        if "label" in value:
            return value["label"] or ""
        # Generic dict — fall through to JSON serialisation.
        try:
            return json.dumps(value, cls=DjangoJSONEncoder, ensure_ascii=False)
        except Exception:
            return str(value)

    # MULTI_CHOICES: [{"id": "…", "label": "Tag1"}, …]
    if isinstance(value, list):
        if value and isinstance(value[0], dict) and "label" in value[0]:
            return ", ".join(
                str(item.get("label") or "") for item in value if isinstance(item, dict)
            )
        # List of primitives or mixed — join as strings.
        try:
            return json.dumps(value, cls=DjangoJSONEncoder, ensure_ascii=False)
        except Exception:
            return ", ".join(str(v) for v in value)

    # Primitives and everything else — return as-is so downstream renderers
    # can apply their own type-specific formatting (e.g. number alignment in
    # Excel).
    return value


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

class ReportDataMapper:
    """
    Projects and flattens serialised report rows for file export.

    All methods are static; the class is a namespace, not instantiated.
    """

    @staticmethod
    def map_row_for_export(row: dict, visible_columns: list[dict]) -> dict:
        """
        Project a single serialised row to only *visible_columns*.

        Parameters
        ----------
        row : dict
            One row of ``serializer_class(instance).data`` / a single item
            from ``serializer_class(queryset, many=True).data``.
        visible_columns : list[dict]
            Each entry must have ``"key"`` (serializer output key or dot-path)
            and ``"label"`` (human-readable column header).

        Returns
        -------
        dict
            Maps ``label → display_value``, ordered to match
            *visible_columns*.

        Notes
        -----
        This is the per-row primitive used by ``map_for_export`` and by
        ``generic_report_export_task``'s row generator so a report can be
        streamed one row at a time instead of materialising the whole
        result set as a list before export (see VAMSG-1616).
        """
        flat: dict = {}
        for col in visible_columns:
            key = col.get("key", "")
            label = col.get("label", key)
            raw_value = _resolve_dotpath(row, key)
            flat[label] = _extract_display_value(raw_value)
        return flat

    @staticmethod
    def map_for_export(
        raw_data: list[dict],
        visible_columns: list[dict],
    ) -> list[dict]:
        """
        Convert serialised rows into export-ready flat dicts.

        Parameters
        ----------
        raw_data : list[dict]
            Output of ``serializer_class(queryset, many=True).data`` — a list
            of OrderedDicts (DRF serializer output).
        visible_columns : list[dict]
            Each entry must have ``"key"`` (serializer output key or dot-path)
            and ``"label"`` (human-readable column header).  This list is
            produced server-side by ``generate_table_schema`` so it reflects
            the user's saved visibility/order preferences.

        Returns
        -------
        list[dict]
            Each dict maps ``label → display_value``, ordered to match
            *visible_columns*.  Ready to be passed directly to
            ``ReportExportService.export_csv / export_excel / export_pdf``.

        Notes
        -----
        * When *visible_columns* is empty or ``None``, every key in the first
          row is included with the key itself as the header (graceful
          degradation).
        * Missing keys in a row produce ``""`` rather than raising.
        * Kept for callers that already hold the full result set in memory
          (e.g. small reports/tests). ``generic_report_export_task`` no
          longer uses this for large exports — see ``map_row_for_export``.
        """
        if not raw_data:
            return []

        # Graceful fallback: no column spec → use all keys from first row.
        if not visible_columns:
            first = raw_data[0]
            visible_columns = [{"key": k, "label": k} for k in first.keys()]
            logger.warning(
                "ReportDataMapper: no visible_columns supplied; "
                "falling back to all %d keys from first row.",
                len(visible_columns),
            )

        return [
            ReportDataMapper.map_row_for_export(row, visible_columns)
            for row in raw_data
        ]
