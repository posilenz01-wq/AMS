"""
Model Variable Builder — introspects Django models to produce metric and
group_by entries for the chart schema.

Rules
─────
Metrics (Y-axis)
  • Integer / Decimal / Float fields that have no ``.choices`` → Sum aggregation
  • Naming: ``<orm_prefix>__<field>_sum``  (no leading ``__`` when prefix is "")

Group-by (X-axis)
  • ForeignKey to non-User model     → value_field=``..._id``, label_field=``...__name``
  • ForeignKey to the User model     → value_field=``..._id``, label_field=``...__email``
  • CharField / TextField w/ choices → value_field=``<field>``, label_field=None

Skipped globally
  • Reverse relations (no ``.column`` attribute)
  • UUIDField, JSONField, BooleanField, DateTimeField, DateField, EmailField,
    URLField, PhoneNumberField, SlugField, GenericForeignKey
  • Fields named in GLOBAL_EXCLUDED_FIELDS
  • Fields named in the per-spec ``excluded_fields`` list
"""

from django.contrib.auth import get_user_model
from django.db import models


# ---------------------------------------------------------------------------
# Global exclusions (apply to every model, every spec)
# ---------------------------------------------------------------------------

GLOBAL_EXCLUDED_FIELDS: frozenset[str] = frozenset(
    {
        "id",
        "company",
        "created_at",
        "updated_at",
        "updated_by",
        "is_active",
        "is_deleted",
        "is_disposed",
        "history",
        "validation_errors",
        "validation_status",
        "form_data",
        "form_data_snapshot",
        "visible_fields",
        "custom_field_data",
    }
)

# Field types that are valid metric sources (must have no choices)
_METRIC_FIELD_TYPES = (
    models.DecimalField,
    models.FloatField,
    models.IntegerField,
    models.PositiveIntegerField,
    models.PositiveSmallIntegerField,
    models.PositiveBigIntegerField,
    models.SmallIntegerField,
    models.BigIntegerField,
)

# Field types that are always skipped for both metrics and group_by
_SKIP_FIELD_TYPES = (
    models.UUIDField,
    models.JSONField,
    models.BooleanField,
    models.DateTimeField,
    models.DateField,
    models.EmailField,
    models.URLField,
    models.SlugField,
    models.AutoField,
    models.BigAutoField,
)


def _prefixed(orm_prefix: str, field_name: str) -> str:
    """Return ``<orm_prefix>__<field_name>`` or just ``<field_name>`` when prefix is empty."""
    return f"{orm_prefix}__{field_name}" if orm_prefix else field_name


class ModelVariableBuilder:
    """Build dynamic metric and group_by entries from a Django model class."""

    @classmethod
    def build_metrics(
        cls,
        model_class,
        orm_prefix: str,
        label_prefix: str,
        excluded_fields: list[str] | None = None,
    ) -> list[dict]:
        """Return a list of metric dicts derived from numeric fields on *model_class*.

        Each entry:
            {
                "id":        "<orm_prefix>__<field>_sum",  # unique widget metric id
                "label":     "<label_prefix> - Total <verbose_name>",
                "orm_field": "<orm_prefix>__<field>",     # ORM path for Sum()
            }

        The ``orm_field`` key is only consumed by ``ChartDataEngine`` and is NOT
        present in the static CHART_SCHEMA metric entries.  The engine uses it to
        resolve dynamic Sum annotations at query time.
        """
        excluded = GLOBAL_EXCLUDED_FIELDS | frozenset(excluded_fields or [])
        results: list[dict] = []

        for field in model_class._meta.get_fields():
            # Skip reverse relations
            if not hasattr(field, "column"):
                continue
            if field.name in excluded:
                continue
            if isinstance(field, _SKIP_FIELD_TYPES):
                continue
            if isinstance(field, models.ForeignKey):
                continue
            if isinstance(field, _METRIC_FIELD_TYPES) and not field.choices:
                orm_field = _prefixed(orm_prefix, field.name)
                results.append(
                    {
                        "id":        f"{orm_field}_sum",
                        "label":     f"{label_prefix} - Total {field.verbose_name.title()}",
                        "orm_field": orm_field,
                    }
                )

        return results

    @classmethod
    def build_group_by(
        cls,
        model_class,
        orm_prefix: str,
        label_prefix: str,
        excluded_fields: list[str] | None = None,
    ) -> list[dict]:
        """Return a list of group_by dicts derived from FK and choices fields.

        Each entry has the same shape as a static CHART_SCHEMA group_by entry:
            {
                "id":          "<orm_prefix>__<field>",  (or just "<field>" at root)
                "label":       "<label_prefix> - <verbose_name>",
                "value_field": ORM path used in .values() for DB grouping,
                "label_field": ORM path for the human label (or None for choices),
            }
        """
        excluded = GLOBAL_EXCLUDED_FIELDS | frozenset(excluded_fields or [])
        User = get_user_model()
        results: list[dict] = []

        for field in model_class._meta.get_fields():
            # Skip reverse relations
            if not hasattr(field, "column"):
                continue
            if field.name in excluded:
                continue
            if isinstance(field, _SKIP_FIELD_TYPES):
                continue

            dim_id = _prefixed(orm_prefix, field.name)

            if isinstance(field, models.ForeignKey):
                related_model = field.related_model
                value_field = _prefixed(orm_prefix, f"{field.name}_id")
                if related_model is User:
                    label_field = _prefixed(orm_prefix, f"{field.name}__email")
                else:
                    label_field = _prefixed(orm_prefix, f"{field.name}__name")
                results.append(
                    {
                        "id":          dim_id,
                        "label":       f"{label_prefix} - {field.verbose_name.title()}",
                        "value_field": value_field,
                        "label_field": label_field,
                    }
                )

            elif isinstance(field, (models.CharField, models.TextField)) and field.choices:
                results.append(
                    {
                        "id":          dim_id,
                        "label":       f"{label_prefix} - {field.verbose_name.title()}",
                        "value_field": _prefixed(orm_prefix, field.name),
                        "label_field": None,
                    }
                )

        return results
