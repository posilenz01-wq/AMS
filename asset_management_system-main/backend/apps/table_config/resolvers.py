"""
Filter Config Resolvers.

FilterConfigResolver
    Inspects a live Django model field instance and returns the appropriate
    (filter_type, filter_config) tuple to embed in a ColumnConfig.

RuntimeFieldConfig
    A drop-in replacement for ColumnConfig for computed / annotated fields
    that have no backing DB column and therefore cannot be auto-resolved.
    Declare these explicitly inside the table's configs/<table>.py file.

Usage (inside configs/asset.py)
--------------------------------
from django.apps import apps
from apps.table_config.resolvers import FilterConfigResolver, RuntimeFieldConfig

Asset = apps.get_model("assets", "Asset")
field = Asset._meta.get_field("location")
filter_type, filter_config = FilterConfigResolver.resolve(field)
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


# ---------------------------------------------------------------------------
# Runtime (computed) field descriptor
# ---------------------------------------------------------------------------

@dataclass
class RuntimeFieldConfig:
    """
    Declares filter/sort behaviour for a computed or annotated field.

    Use this when the field does not exist on the model (e.g. an annotation
    added in the view's ``get_queryset``).  All fields mirror ColumnConfig so
    configs/asset.py can mix ColumnConfig and RuntimeFieldConfig freely.

    relation_type is always "annotation" for RuntimeFieldConfig — the view
    must annotate the queryset before filtering or ordering will work.
    """

    key: str
    label: str
    order: int
    cell_type: str = "textbox"
    sort_key: str = ""
    filter_key: str = ""
    filter_type: str = "text"
    filter_config: Optional[dict] = None
    visible: bool = True
    width: int = 180
    relation_type: str = "annotation"


# ---------------------------------------------------------------------------
# FK → API datasource map
# ---------------------------------------------------------------------------

# Maps Django model class names to their list API endpoints.
# Extend this dict when a new FK relation is added to any table config.
_FK_API_MAP: dict[str, str] = {
    "Location":       "/api/v1/master/locations/dropdown/",
    "AssetCategory":  "/api/v1/assets/asset-categories/dropdown/",
    "AssetStatus":    "/api/v1/assets/addon/asset-statuses/dropdown/",
    "AssetType":      "/api/v1/master/asset-types/dropdown/",
    "AssetCondition": "/api/v1/master/asset-conditions/dropdown/",
    "Department":     "/api/v1/company/departments/dropdown/",
    "Manufacturer":   "/api/v1/assets/manufacturers/dropdown/",
    "Supplier":       "/api/v1/suppliers/suppliers/dropdown/",
    "User":           "/api/v1/users/dropdown/",
    # master.Model (asset model/variant)
    "Model":            "/api/v1/master/models/dropdown/",
    # workflow models
    "WorkflowTemplate": "/api/v1/workflows/workflow-templates/",
    # schedule / activity masters
    "ActivityType":      "/api/v1/master/schedule/activity-types/dropdown/",
    "UserGroup":         "/api/v1/master/schedule/user-groups/dropdown/",
    "CostTemplate":      "/api/v1/master/schedule/cost-templates/dropdown/",
    "ChecklistTemplate": "/api/v1/master/schedule/checklist-templates/dropdown/",
    # asset
    "Asset":             "/api/v1/assets/dropdown/",
    # schedule (used in activity filter)
    "Schedule":          "/api/v1/schedule/schedules/dropdown/",
}

# Django model class names that are backed by django-mptt and should be
# rendered as a tree picker on the frontend.
_MPTT_MODELS: frozenset[str] = frozenset({"Location", "AssetCategory"})

# Maps Django model class names to the ORM field used for sorting.
# Needed when label_key is a computed/serializer field with no backing DB column
# (e.g. User.name is computed from first_name + last_name — not a real column).
_FK_SORT_FIELD_MAP: dict[str, str] = {
    "User": "first_name",  # no `name` DB column; sort by first_name (matches displayed full name)
}


# ---------------------------------------------------------------------------
# Resolver
# ---------------------------------------------------------------------------

class FilterConfigResolver:
    """
    Resolves Django model field instances to (filter_type, filter_config) pairs.

    All imports of ``django.db.models`` are deferred to method bodies to avoid
    triggering the Django app registry before it is ready.
    """

    @classmethod
    def resolve(cls, django_field) -> tuple[str, Optional[dict]]:
        """Return *(filter_type, filter_config)* for the given Django model field."""
        from django.db import models as dm

        if isinstance(django_field, (dm.ForeignKey, dm.OneToOneField)):
            return cls._resolve_fk(django_field)

        if isinstance(django_field, dm.BooleanField):
            return "boolean", None

        if isinstance(
            django_field,
            (
                dm.IntegerField,
                dm.PositiveIntegerField,
                dm.PositiveSmallIntegerField,
                dm.SmallIntegerField,
                dm.BigIntegerField,
                dm.DecimalField,
                dm.FloatField,
            ),
        ):
            return "number", {"operators": ["exact", "gte", "lte", "gt", "lt"]}

        if isinstance(django_field, (dm.DateField, dm.DateTimeField)):
            return "date", {"operators": ["exact", "gte", "lte"]}

        # CharField / TextField with explicit choices → static select
        if isinstance(django_field, (dm.CharField, dm.TextField)):
            if django_field.choices:
                options = [
                    {"label": str(display), "value": value}
                    for value, display in django_field.choices
                ]
                return "select_choice", {"multiple": True, "options": options, "label_key": "label", "value_key": "value"}
            return "text", None

        # Fallback for EmailField, URLField, SlugField, UUIDField, etc.
        return "text", None

    @classmethod
    def _resolve_fk(cls, django_field) -> tuple[str, dict]:
        """
        Resolve filter type and config for a ForeignKey or OneToOneField.

        Looks up the related model name in ``_FK_API_MAP`` to obtain a real
        dropdown API URL.  Falls back to the ``empty-options`` stub endpoint
        when the model is not mapped — the async-select widget still renders
        without errors, it just shows no options.

        MPTT models (``Location``, ``AssetCategory``, and any model exposing
        a ``get_ancestors`` method) receive ``"tree"`` as the filter type;
        all other FK models receive ``"select"``.
        """
        related_model = django_field.related_model
        model_name = related_model.__name__

        is_mptt = (
            model_name in _MPTT_MODELS
            or hasattr(related_model, "get_ancestors")
        )

        # Fall back to the empty-options stub so the async-select widget
        # renders without errors even for unmapped models.  Developers should
        # add missing models to _FK_API_MAP to provide real data.
        fallback_api = f"/api/v1/table-config/empty-options/?model={model_name}"
        config = {
            "multiple": True,
            "async": True,
            "api_datasource": _FK_API_MAP.get(model_name, fallback_api),
            "label_key": "name",
            "value_key": "id",
        }

        return ("tree" if is_mptt else "select"), config
