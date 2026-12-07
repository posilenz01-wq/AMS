"""
Service functions for validating and expanding custom-field payload data.

These functions operate on the ``custom_fields`` JSONField carried by any
model that uses ``CustomFieldModelMixin``.

Public API
----------
get_definitions_map(content_type)
    Return ``{str(uuid): CustomFieldDefinition}`` for the given ContentType,
    including ``select_related("list_master")`` so choices resolution is
    handled in a single query.

validate_custom_fields_payload(model_cls, data, *, enforce_mandatory)
    Validate a raw ``custom_fields`` dict against the tenant-scoped definitions
    for ``model_cls``.  Returns the cleaned dict.  Raises DRF
    ``ValidationError`` on any violation.

expand_custom_fields_for_read(model_cls, custom_fields_data)
    Enrich a raw ``custom_fields`` dict for API output.  Each key is replaced
    with a rich dict ``{slug, label, field_type, hint_text, is_mandatory, value}``.
    CHOICES values become ``{id, label}``; MULTI_CHOICES become
    ``[{id, label}, ...]``.  Keys absent from the definitions map are kept as-is
    under their original UUID key.
"""
import logging
import re
from datetime import date, datetime
from typing import Any

from django.contrib.contenttypes.models import ContentType
from rest_framework import serializers

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Definitions helper
# ---------------------------------------------------------------------------

def get_definitions_map(content_type: ContentType) -> dict:
    """
    Return a dict mapping ``definition.slug`` → ``CustomFieldDefinition``
    for all definitions attached to ``content_type``.

    Uses the ``CompanyManager`` (tenant-scoped automatically via thread-local
    company context).  ``select_related("list_master")`` is applied so that
    choices-field option lookups do not trigger additional queries.

    Parameters
    ----------
    content_type : ContentType
        The Django ContentType for the target model.

    Returns
    -------
    dict[str, CustomFieldDefinition]
        Keyed by slug — e.g. ``{"purchase_year": <CustomFieldDefinition>}``.
    """
    # Inline import to avoid circular-import at module load time.
    from apps.custom_forms.models import CustomFieldDefinition

    qs = (
        CustomFieldDefinition.objects
        .filter(content_type=content_type)
        .select_related("list_master")
        .prefetch_related("list_master__options")
    )
    return {defn.slug: defn for defn in qs}


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

def validate_custom_fields_payload(
    model_cls,
    data: dict,
    *,
    enforce_mandatory: bool = False,
    definitions_map: dict | None = None,
) -> dict:
    """
    Validate ``data`` (a raw ``custom_fields`` dict from the request) against
    the tenant-scoped ``CustomFieldDefinition`` records for ``model_cls``.

    Steps
    -----
    1. Resolve definitions map for the model's ContentType.
    2. Reject unknown UUIDs (keys not present in the definitions map).
    3. Coerce and validate each submitted value by ``field_type`` and the
       field's ``validation_rules``.
    4. If ``enforce_mandatory=True``, raise when a mandatory definition has
       no value in ``data``.

    Parameters
    ----------
    model_cls :
        The concrete model class (must use ``CustomFieldModelMixin``).
    data : dict
        Raw ``{slug: value}`` dict from the incoming request.
    enforce_mandatory : bool
        When ``True`` all mandatory fields must be present in ``data``
        (use on create; set ``False`` on partial update).

    Returns
    -------
    dict
        Cleaned / coerced ``{slug: value}`` dict, ready to be stored in
        the ``custom_fields`` JSONField.

    Raises
    ------
    rest_framework.serializers.ValidationError
        On any validation violation.
    """

    if definitions_map is not None:
        definitions = definitions_map
    else:
        ct = ContentType.objects.get_for_model(model_cls)
        definitions = get_definitions_map(ct)

    if not data:
        if enforce_mandatory:
            _check_mandatory_from_definitions(definitions, {})
        return {}

    errors: dict[str, Any] = {}
    cleaned: dict[str, Any] = {}

    for key, value in data.items():
        defn = definitions.get(key)

        # --- unknown field ------------------------------------------------
        if defn is None:
            errors[key] = "Unknown custom field slug."
            continue

        # --- None / missing treated as "not provided" → skip coercion ----
        if value is None:
            cleaned[defn.slug] = value
            continue

        # --- type coercion + validation_rules ----------------------------
        try:
            cleaned_value = _coerce_and_validate(defn, value)
        except serializers.ValidationError as exc:
            errors[defn.slug] = (
                exc.detail[0] if isinstance(exc.detail, list) else str(exc.detail)
            )
            continue

        cleaned[defn.slug] = cleaned_value

    if errors:
        raise serializers.ValidationError(errors)

    if enforce_mandatory:
        _check_mandatory_from_definitions(definitions, cleaned)

    return cleaned


def _check_mandatory_from_definitions(definitions: dict, cleaned: dict) -> None:
    """Raise ValidationError listing all mandatory fields absent from ``cleaned``."""
    missing = [
        slug
        for slug, defn in definitions.items()
        if defn.is_mandatory and slug not in cleaned
    ]
    if missing:
        raise serializers.ValidationError(
            {slug: "This field is mandatory." for slug in missing}
        )

def _coerce_and_validate(defn, value: Any) -> Any:
    """
    Coerce ``value`` to the Python type expected by ``defn.field_type`` and
    apply the constraints in ``defn.validation_rules``.

    Raises ``serializers.ValidationError`` with a human-readable message on
    any failure.
    """
    from apps.custom_forms.models import CFFieldType

    ft = defn.field_type
    rules = defn.validation_rules or {}

    if ft in (CFFieldType.TEXTBOX, CFFieldType.MULTILINE_TEXT, CFFieldType.EMAIL):
        return _validate_text(defn, str(value), rules)

    if ft == CFFieldType.NUMERIC:
        return _validate_numeric(defn, value, rules)

    if ft == CFFieldType.DECIMAL:
        return _validate_decimal(defn, value, rules)

    if ft == CFFieldType.DATE:
        return _validate_date(defn, value, rules)

    if ft == CFFieldType.CHOICES:
        return _validate_choices(defn, value)

    if ft == CFFieldType.MULTI_CHOICES:
        return _validate_multi_choices(defn, value, rules)

    # Fallback — unknown type, pass through
    return value


# ---------------------------------------------------------------------------
# Per-type validators
# ---------------------------------------------------------------------------

def _validate_text(defn, value: str, rules: dict) -> str:
    trim = rules.get("trim", True)
    if trim:
        value = value.strip()

    allow_ws = rules.get("allow_whitespace_only", False)
    if not allow_ws and not value.replace(" ", ""):
        raise serializers.ValidationError(
            f"'{defn.slug}' must not be whitespace-only."
        )

    min_len = rules.get("min_length")
    max_len = rules.get("max_length")
    if min_len is not None and len(value) < min_len:
        raise serializers.ValidationError(
            f"'{defn.slug}' must be at least {min_len} characters."
        )
    if max_len is not None and len(value) > max_len:
        raise serializers.ValidationError(
            f"'{defn.slug}' must be at most {max_len} characters."
        )

    regex = rules.get("regex")
    if regex:
        try:
            if not re.fullmatch(regex, value):
                raise serializers.ValidationError(
                    f"'{defn.slug}' does not match required pattern."
                )
        except re.error as exc:
            logger.warning(
                "Invalid regex in validation_rules for field %s: %s", defn.slug, exc
            )

    return value


def _validate_numeric(defn, value: Any, rules: dict) -> int:
    try:
        coerced = int(value)
    except (TypeError, ValueError):
        raise serializers.ValidationError(
            f"'{defn.slug}' must be an integer."
        )

    allow_negative = rules.get("allow_negative", True)
    allow_zero = rules.get("allow_zero", True)
    if not allow_negative and coerced < 0:
        raise serializers.ValidationError(
            f"'{defn.slug}' must not be negative."
        )
    if not allow_zero and coerced == 0:
        raise serializers.ValidationError(
            f"'{defn.slug}' must not be zero."
        )

    min_val = rules.get("min_value")
    max_val = rules.get("max_value")
    if min_val is not None and coerced < int(min_val):
        raise serializers.ValidationError(
            f"'{defn.slug}' must be ≥ {min_val}."
        )
    if max_val is not None and coerced > int(max_val):
        raise serializers.ValidationError(
            f"'{defn.slug}' must be ≤ {max_val}."
        )

    return coerced


def _validate_decimal(defn, value: Any, rules: dict) -> float:
    try:
        coerced = float(value)
    except (TypeError, ValueError):
        raise serializers.ValidationError(
            f"'{defn.slug}' must be a decimal number."
        )

    min_val = rules.get("min_value")
    max_val = rules.get("max_value")
    if min_val is not None and coerced < float(min_val):
        raise serializers.ValidationError(
            f"'{defn.slug}' must be ≥ {min_val}."
        )
    if max_val is not None and coerced > float(max_val):
        raise serializers.ValidationError(
            f"'{defn.slug}' must be ≤ {max_val}."
        )

    decimal_places = rules.get("decimal_places")
    if decimal_places is not None:
        # Round to specified decimal places to enforce precision.
        coerced = round(coerced, int(decimal_places))

    return coerced


def _validate_date(defn, value: Any, rules: dict) -> str:
    if isinstance(value, date):
        parsed = value
    elif isinstance(value, str):
        try:
            parsed = datetime.strptime(value, "%Y-%m-%d").date()
        except ValueError:
            raise serializers.ValidationError(
                f"'{defn.slug}' must be a valid date in YYYY-MM-DD format."
            )
    else:
        raise serializers.ValidationError(
            f"'{defn.slug}' must be a date string (YYYY-MM-DD)."
        )

    today = date.today()
    allow_future = rules.get("allow_future_date", True)
    allow_past = rules.get("allow_past_date", True)

    if not allow_future and parsed > today:
        raise serializers.ValidationError(
            f"'{defn.slug}' must not be a future date."
        )
    if not allow_past and parsed < today:
        raise serializers.ValidationError(
            f"'{defn.slug}' must not be a past date."
        )

    min_date_str = rules.get("min_date")
    max_date_str = rules.get("max_date")
    if min_date_str:
        min_date = datetime.strptime(min_date_str, "%Y-%m-%d").date()
        if parsed < min_date:
            raise serializers.ValidationError(
                f"'{defn.slug}' must be on or after {min_date_str}."
            )
    if max_date_str:
        max_date = datetime.strptime(max_date_str, "%Y-%m-%d").date()
        if parsed > max_date:
            raise serializers.ValidationError(
                f"'{defn.slug}' must be on or before {max_date_str}."
            )

    max_days = rules.get("max_days_from_today")
    if max_days is not None:
        delta = (parsed - today).days
        if delta > int(max_days):
            raise serializers.ValidationError(
                f"'{defn.slug}' must be within {max_days} days from today."
            )

    return parsed.strftime("%Y-%m-%d")


def _validate_choices(defn, value: Any) -> str:
    """Validate a single-select UUID against the definition's list_master options."""
    valid_ids = _get_option_ids(defn)
    value_str = str(value)
    if value_str not in valid_ids:
        raise serializers.ValidationError(
            f"'{defn.slug}': '{value_str}' is not a valid option."
        )
    return value_str


def _validate_multi_choices(defn, value: Any, rules: dict) -> list:
    """Validate a multi-select list of UUIDs against the definition's list_master options."""
    if not isinstance(value, list):
        raise serializers.ValidationError(
            f"'{defn.slug}' must be a list of option UUIDs."
        )

    valid_ids = _get_option_ids(defn)
    invalid = [str(v) for v in value if str(v) not in valid_ids]
    if invalid:
        raise serializers.ValidationError(
            f"'{defn.slug}': invalid option(s): {invalid}."
        )

    # min_sel/max_sel enforcement commented out — not needed now
    # min_sel = rules.get("min_selections")
    # max_sel = rules.get("max_selections")
    # if min_sel is not None and len(value) < int(min_sel):
    #     raise serializers.ValidationError(
    #         f"'{defn.slug}' requires at least {min_sel} selection(s)."
    #     )
    # if max_sel is not None and len(value) > int(max_sel):
    #     raise serializers.ValidationError(
    #         f"'{defn.slug}' allows at most {max_sel} selection(s)."
    #     )

    return [str(v) for v in value]


def _get_option_ids(defn) -> set:
    """Return a set of valid option UUID strings for a choices-type definition."""
    if defn.list_master is None:
        return set()
    # options are pre-fetched via prefetch_related in get_definitions_map.
    try:
        options = defn.list_master.active_options  # to_attr from prefetch
    except AttributeError:
        options = defn.list_master.options.all()
    return {str(opt.pk) for opt in options}


# ---------------------------------------------------------------------------
# Read expansion
# ---------------------------------------------------------------------------

def expand_custom_fields_for_read(
    model_cls, custom_fields_data: dict, *, definitions: dict | None = None
) -> dict:
    """
    Enrich a raw ``custom_fields`` dict for API output.

    For each key in ``custom_fields_data``:
    - If the key maps to a known ``CustomFieldDefinition``, it is replaced with
      a dict containing ``slug``, ``label``, ``field_type``, ``hint_text``,
      ``is_mandatory``, and ``value`` (type-enriched for CHOICES fields).
    - If the key is unknown (definition deleted / tenant mismatch), the raw
      ``{<uuid>: value}`` entry is preserved unchanged.

    CHOICES ``value`` format::

        {"id": "<option-uuid>", "label": "Option Label"}

    MULTI_CHOICES ``value`` format::

        [{"id": "<option-uuid>", "label": "Option Label"}, ...]

    Parameters
    ----------
    model_cls :
        Concrete model class using ``CustomFieldModelMixin``.
    custom_fields_data : dict
        Raw ``{slug: raw_value}`` dict (as stored in the JSONField).
    definitions : dict | None
        Optional pre-fetched definitions map (slug → CustomFieldDefinition).
        When supplied (e.g. cached by the list serializer), the DB query inside
        ``get_definitions_map`` is skipped entirely. Pass ``None`` to have it
        resolved automatically (single-object serialization path).

    Returns
    -------
    dict
        Enriched representation keyed by the same slugs.
    """
    if definitions is None:
        ct = ContentType.objects.get_for_model(model_cls)
        definitions = get_definitions_map(ct)

    from apps.custom_forms.models import CFFieldType

    result: dict = {}

    for key, raw_value in (custom_fields_data or {}).items():
        defn = definitions.get(key)

        if defn is None:
            # Unknown definition — preserve raw entry.
            result[key] = raw_value
            continue

        result[key] = _enrich_entry(defn, raw_value, CFFieldType)

    return result


def _enrich_entry(defn, raw_value, CFFieldType) -> Any:
    """Return a fully enriched dict for a single custom-field entry."""
    enriched_value = raw_value

    if defn.field_type == CFFieldType.CHOICES and raw_value is not None:
        option_map = _build_option_map(defn)
        enriched_value = option_map.get(str(raw_value), {"id": str(raw_value), "label": None})

    elif defn.field_type == CFFieldType.MULTI_CHOICES and isinstance(raw_value, list):
        option_map = _build_option_map(defn)
        enriched_value = [
            option_map.get(str(v), {"id": str(v), "label": None})
            for v in raw_value
        ]

    # Dont need detailed structure for data node, schema is already fetched in seprate API
    # return {
    #     "slug": defn.slug,
    #     "label": defn.label,
    #     "field_type": defn.field_type,
    #     "hint_text": defn.hint_text,
    #     "is_mandatory": defn.is_mandatory,
    #     "value": enriched_value,
    # }
    return enriched_value


def _build_option_map(defn) -> dict:
    """Return ``{str(option.pk): {id, label}}`` for a choices-type field definition."""
    if defn.list_master is None:
        return {}
    try:
        options = defn.list_master.active_options
    except AttributeError:
        options = defn.list_master.options.all()
    return {str(opt.pk): {"id": str(opt.pk), "label": opt.label} for opt in options}
