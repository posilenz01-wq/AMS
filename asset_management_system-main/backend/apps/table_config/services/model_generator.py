"""
ModelTableConfigGenerator â€” derives a TableConfig from a Django model class.

All configuration is passed inline at call-site (inside configs/<app>.py).
No mixin or model-level attributes are required on the model.

Usage (inside configs/asset.py, imported from TableConfigConfig.ready())
-------------------------------------------------------------------------
from django.apps import apps
from apps.table_config.services.model_generator import ModelTableConfigGenerator

ModelTableConfigGenerator.generate_and_register(
    model_class=apps.get_model("assets", "Asset"),
    name="asset",
    label="Asset Listing",
    exclude_fields={...},
    sub_models={...},
    ...
)

Generation pipeline
-------------------
Step A  Direct concrete fields on the root model.
Step B  Sub-models declared in ``sub_models`` (one level deep).
Step C  Apply ``column_patches`` to adjust auto-generated columns.
Step D  Append ``extra_columns`` (annotation fields, manual overrides).

Column ordering is spaced by 10 during generation (10, 20, 30â€¦).
Extra columns without an explicit order are placed after generated columns.

Global field exclusions applied before any caller-supplied ones
---------------------------------------------------------------
id, company, is_deleted, lft, rght, tree_id, level, custom_fields, history
"""
from __future__ import annotations

import logging
from typing import Optional

logger = logging.getLogger(__name__)

# Fields always excluded from every model regardless of caller config.
_GLOBAL_EXCLUDE: frozenset[str] = frozenset({
    "id",
    "company",
    "is_deleted",
    "lft",             # django-mptt internal
    "rght",            # django-mptt internal
    "tree_id",         # django-mptt internal
    "level",           # django-mptt internal
    "custom_fields",   # injected at request time by schema_generator (Layer 3)
    "history",         # simple_history reverse accessor
})

# Default column width per cell_type.
_DEFAULT_WIDTH: dict[str, int] = {
    "textbox": 180,
    "number":  140,
    "date":    140,
    "boolean": 100,
    "badge":   140,
    "link":    200,
}


class ModelTableConfigGenerator:
    """
    Builds a TableConfig by introspecting a model class.

    All heavy imports (django.db.models, ColumnConfig, FilterConfigResolver)
    are deferred to method bodies so this module is safe to import anywhere
    without triggering the Django app registry prematurely.
    """

    @classmethod
    def generate_and_register(
        cls,
        model_class,
        *,
        name: str,
        label: str,
        content_type_label: str = "",
        exclude_fields: Optional[set] = None,
        sub_models: Optional[dict] = None,
        fk_display_fields: Optional[dict] = None,
        page_size: int = 20,
        visible_by_default: Optional[set] = None,
        filter_config_overrides: Optional[dict] = None,
        cell_type_overrides: Optional[dict] = None,
        column_patches: Optional[dict] = None,
        extra_columns: Optional[list] = None,
        extra_cf_injections: Optional[list] = None,
    ) -> None:
        """
        Generate a TableConfig from *model_class* and register it.

        Parameters
        ----------
        model_class
            The Django model to introspect.
        name
            Registry key â€” unique across the process (used in API URLs).
        label
            Human-readable table label surfaced in the frontend.
        content_type_label
            "app_label.model_name" for ContentType resolution.
            Auto-derived from model._meta if omitted.
        exclude_fields
            Extra field names to skip on the root model, *in addition to*
            global defaults (id, company, is_deleted, lft, rght, tree_id,
            level, custom_fields, history).
        sub_models
            One-level sub-model traversal.  Keys are reverse accessor names on
            the root model.  Values are dicts::

                relation       : "o2o" | "o2m"   (required)
                include_fields : set[str]         (whitelist; takes priority over exclude_fields)
                exclude_fields : set[str]         (blacklist; applied when include_fields absent)

        fk_display_fields
            Override the display leaf for FK fields.  Plain key = root FK;
            dotted key = sub-model FK.  Falls back to ``"name"`` when absent.
            e.g. ``{"assigned_to": "email", "purchase_info.vendor": "code"}``
        page_size
            Default pagination page size.
        visible_by_default
            Set of field paths (dotted, e.g. ``"asset_status"``) that should
            be visible on the initial page load.  All others default to hidden.
        filter_config_overrides
            field_path â†’ filter_config dict to replace the auto-resolved config.
            e.g. ``{"rfid_epc_id": {"operators": ["exact"]}}``
        cell_type_overrides
            field_path â†’ cell_type string.
            e.g. ``{"asset_status": "badge"}``
        column_patches
            column_key â†’ patch dict applied after generation.  Can change any
            ColumnConfig attribute (label, width, visible, filter_config, etc.)
            e.g. ``{"asset_status.name": {"label": "Status", "width": 120}}``
        extra_columns
            List of ColumnConfig / RuntimeFieldConfig objects appended after
            the auto-generated columns.  Use for annotation fields or any
            column the generator cannot derive from model introspection.
        """
        from apps.table_config.registry import registry
        table_config = cls.generate(
            model_class=model_class,
            name=name,
            label=label,
            content_type_label=content_type_label,
            exclude_fields=exclude_fields,
            sub_models=sub_models,
            fk_display_fields=fk_display_fields,
            page_size=page_size,
            visible_by_default=visible_by_default,
            filter_config_overrides=filter_config_overrides,
            cell_type_overrides=cell_type_overrides,
            column_patches=column_patches,
            extra_columns=extra_columns,
            extra_cf_injections=extra_cf_injections,
        )
        registry.register(table_config)

    @classmethod
    def generate(
        cls,
        model_class,
        *,
        name: str,
        label: str,
        content_type_label: str = "",
        exclude_fields: Optional[set] = None,
        sub_models: Optional[dict] = None,
        fk_display_fields: Optional[dict] = None,
        page_size: int = 20,
        visible_by_default: Optional[set] = None,
        filter_config_overrides: Optional[dict] = None,
        cell_type_overrides: Optional[dict] = None,
        column_patches: Optional[dict] = None,
        extra_columns: Optional[list] = None,
        extra_cf_injections: Optional[list] = None,
    ):
        """Return a TableConfig for *model_class* without registering it."""
        from apps.table_config.registry import TableConfig

        content_type_label = content_type_label or _derive_content_type_label(model_class)

        # Merge global + caller-supplied exclusions.
        exclude_root    = _GLOBAL_EXCLUDE | (exclude_fields or set())
        sub_models      = sub_models or {}
        fk_display      = fk_display_fields or {}
        visible_set     = visible_by_default or set()
        filter_overrides = filter_config_overrides or {}
        cell_overrides   = cell_type_overrides or {}
        patches          = column_patches or {}

        columns = []
        order   = 10

        # -------------------------------------------------------------------
        # Step A â€” Direct fields on the root model
        # -------------------------------------------------------------------
        for field in _concrete_fields(model_class):
            if field.name in exclude_root:
                continue
            col = cls._make_column(
                field=field,
                field_path=field.name,
                relation_type=_direct_relation_type(field),
                fk_display=fk_display,
                order=order,
                visible_set=visible_set,
                filter_overrides=filter_overrides,
                cell_overrides=cell_overrides,
                parent_relation=None,
                parent_relation_type=None,
            )
            if col is not None:
                columns.append(col)
                order += 10

        # -------------------------------------------------------------------
        # Step B â€” Sub-models (one level deep)
        # -------------------------------------------------------------------
        for related_name, sub_cfg in sub_models.items():
            sub_relation_type = sub_cfg["relation"]            # "o2o" | "o2m"
            include_fields    = sub_cfg.get("include_fields")  # whitelist or None
            sub_exclude       = sub_cfg.get("exclude_fields", set())

            sub_model_class = _resolve_sub_model(model_class, related_name)
            if sub_model_class is None:
                logger.warning(
                    "table_config: could not resolve sub-model '%s' on '%s'",
                    related_name, model_class.__name__,
                )
                continue

            for field in _concrete_fields(sub_model_class):
                if include_fields is not None:
                    if field.name not in include_fields:
                        continue
                else:
                    if field.name in _GLOBAL_EXCLUDE or field.name in sub_exclude:
                        continue

                field_path = f"{related_name}.{field.name}"

                # All fields in an O2M sub-model inherit "o2m" so that
                # RuntimeDjangoFilterBackend applies .distinct().
                # Inside O2O sub-models, FK sub-fields keep "fk".
                if sub_relation_type == "o2m":
                    col_relation_type = "o2m"
                elif _is_fk(field):
                    col_relation_type = "fk"
                else:
                    col_relation_type = sub_relation_type

                col = cls._make_column(
                    field=field,
                    field_path=field_path,
                    relation_type=col_relation_type,
                    fk_display=fk_display,
                    order=order,
                    visible_set=visible_set,
                    filter_overrides=filter_overrides,
                    cell_overrides=cell_overrides,
                    parent_relation=related_name,
                    parent_relation_type=sub_relation_type,
                )
                if col is not None:
                    columns.append(col)
                    order += 10

        # -------------------------------------------------------------------
        # Step C â€” Apply column patches
        # -------------------------------------------------------------------
        col_map = {col.key: col for col in columns}
        for col_key, patch in patches.items():
            if col_key in col_map:
                for attr, val in patch.items():
                    setattr(col_map[col_key], attr, val)
            else:
                logger.warning(
                    "table_config: patch target '%s' not found in generated "
                    "columns for table '%s'",
                    col_key, name,
                )

        # -------------------------------------------------------------------
        # Step D â€” Append extra columns
        # -------------------------------------------------------------------
        for extra_col in (extra_columns or []):
            if not getattr(extra_col, "order", None):
                extra_col.order = order
                order += 10
            columns.append(extra_col)

        columns.sort(key=lambda c: c.order)

        return TableConfig(
            name=name,
            label=label,
            content_type_label=content_type_label,
            columns=columns,
            pagination=True,
            page_size=page_size,
            enable_multi_filter=True,
            extra_cf_injections=extra_cf_injections or [],
        )

    # -----------------------------------------------------------------------
    # Column factory
    # -----------------------------------------------------------------------

    @classmethod
    def _make_column(
        cls,
        field,
        field_path: str,
        relation_type: str,
        fk_display: dict,
        order: int,
        visible_set: set,
        filter_overrides: dict,
        cell_overrides: dict,
        parent_relation: Optional[str],
        parent_relation_type: Optional[str],
    ):
        """
        Build a single ``ColumnConfig`` from a Django model field and its context.

        Parameters
        ----------
        field
            The concrete Django model field to process.
        field_path
            Dotted path used as the key in ``visible_by_default``,
            ``filter_config_overrides``, and ``cell_type_overrides``.
            e.g. ``"asset_status"`` for root fields or
            ``"purchase_info.vendor"`` for sub-model fields.
        relation_type
            One of ``"direct"``, ``"fk"``, ``"o2o"``, ``"o2m"``.
            Propagated from the parent sub-model relation type for sub-fields.
        fk_display
            Map of field path → display leaf for FK fields.  Used to build
            the dotted ``key`` (e.g. ``"assigned_to_detail.email"``) and the
            sort key suffix.
        order
            Numeric position assigned to this column.
        visible_set
            Set of field paths that should be visible by default.
        filter_overrides
            field_path → ``filter_config`` dict replacing the auto-resolved one.
        cell_overrides
            field_path → ``cell_type`` string.
        parent_relation
            Accessor name of the parent sub-model (e.g. ``"purchase_info"``).
            ``None`` for root-model fields.
        parent_relation_type
            ``"o2o"`` or ``"o2m"`` for sub-model fields; ``None`` for root fields.

        Returns ``None`` if the field cannot be mapped (guarded by inner logic).
        """
        from django.db import models as dm
        from apps.table_config.registry import ColumnConfig
        from apps.table_config.resolvers import FilterConfigResolver, _FK_SORT_FIELD_MAP

        is_fk_field = isinstance(field, (dm.ForeignKey, dm.OneToOneField))

        # --- KEY -----------------------------------------------------------
        # All relational accessors are serialised with a "_detail" suffix.
        # O2M parent segments carry "[*]" to signal array vs dict:
        #   root FK     location              → location_detail.<leaf>
        #   sub O2O FK  purchase_info.vendor  → purchase_info_detail.vendor_detail.<leaf>
        #   sub O2O dir purchase_info.date    → purchase_info_detail.date
        #   sub O2M FK  warranties.vendor     → warranties_detail[*].vendor_detail.<leaf>
        #   sub O2M dir warranties.end_date   → warranties_detail[*].end_date
        #
        # Leaf resolution for FK fields (first match wins):
        #   1. fk_display["<parent_relation>.<field.name>"]  — dotted sub-model key
        #   2. fk_display["<field.name>"]                    — plain field key
        #   3. "name"                                        — safe default
        if parent_relation:
            # O2M returns a list → annotate with [*]; O2O returns a dict.
            parent_segment = (
                f"{parent_relation}_detail[*]"
                if parent_relation_type == "o2m"
                else f"{parent_relation}_detail"
            )
            if is_fk_field:
                leaf = (
                    fk_display.get(f"{parent_relation}.{field.name}")
                    or fk_display.get(field.name)
                    or "name"
                )
                key  = f"{parent_segment}.{field.name}_detail.{leaf}"
            else:
                key = f"{parent_segment}.{field.name}"
        else:
            if is_fk_field:
                leaf = fk_display.get(field.name) or "name"
                key  = f"{field.name}_detail.{leaf}"
            else:
                key = field.name

        # --- FILTER TYPE + CONFIG -----------------------------------------
        filter_type, auto_filter_cfg = FilterConfigResolver.resolve(field)
        override_cfg = filter_overrides.get(field_path)
        filter_config = override_cfg if override_cfg is not None else auto_filter_cfg

        # --- CELL TYPE -----------------------------------------------------
        cell_type = cell_overrides.get(field_path) or _derive_cell_type(field)

        # --- FILTER KEY (ORM path) ----------------------------------------
        if parent_relation:
            parent_prefix = parent_relation.replace(".", "__")
            filter_key = f"{parent_prefix}__{field.name}"
        else:
            filter_key = field.name

        # --- SORT KEY ------------------------------------------------------
        if parent_relation_type == "o2m" or relation_type == "o2m":
            sort_key = ""
        elif is_fk_field:
            # Prefer a DB-backed sort field for models whose display label_key
            # is computed (e.g. User has no `name` column; sort by first_name instead).
            related_model_name = getattr(field.related_model, "__name__", None)
            leaf_for_sort = (
                _FK_SORT_FIELD_MAP.get(related_model_name)
                or (fk_display.get(field.name, "name") if not parent_relation else "name")
            )
            base = (
                f"{parent_relation.replace('.', '__')}__{field.name}"
                if parent_relation else field.name
            )
            sort_key = f"{base}__{leaf_for_sort}"
        else:
            sort_key = (
                f"{parent_relation.replace('.', '__')}__{field.name}"
                if parent_relation else field.name
            )

        # --- VISIBILITY ----------------------------------------------------
        visible = field_path in visible_set

        # --- LABEL ---------------------------------------------------------
        vn = getattr(field, "verbose_name", None)
        label = str(vn).replace("_", " ").title() if vn else field.name.replace("_", " ").title()

        # --- WIDTH ---------------------------------------------------------
        width = _DEFAULT_WIDTH.get(cell_type, 180)

        return ColumnConfig(
            key=key,
            label=label,
            order=order,
            cell_type=cell_type,
            sort_key=sort_key,
            filter_key=filter_key,
            filter_type=filter_type,
            filter_config=filter_config,
            visible=visible,
            width=width,
            relation_type=relation_type,
        )


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------

def _concrete_fields(model_class) -> list:
    """
    Return only the concrete (database-backed) fields of *model_class*.

    ``_meta.get_fields()`` includes reverse relations and virtual fields;
    this function filters to only those with a real ``column`` attribute,
    preserving the definition order from the model's ``_meta``.
    """
    return [f for f in model_class._meta.get_fields() if getattr(f, "column", None) is not None]


def _resolve_sub_model(model_class, related_name: str):
    """
    Return the model class reachable via *related_name* from *model_class*.

    Handles both forward relational fields (``ForeignKey``, ``OneToOneField``)
    and reverse relations (``ForeignObjectRel``).  Returns ``None`` if the
    accessor does not exist or the related model cannot be determined.
    """
    try:
        from django.db.models.fields.related import ForeignObjectRel
        field = model_class._meta.get_field(related_name)
        if isinstance(field, ForeignObjectRel):
            return field.field.model
        return field.related_model
    except Exception:
        return None


def _direct_relation_type(field) -> str:
    """
    Return the ``relation_type`` string for a root-model field.

    FK / O2O fields on the root model are ``"fk"``.
    All other concrete fields are ``"direct"``.
    """
    from django.db import models as dm
    if isinstance(field, (dm.ForeignKey, dm.OneToOneField)):
        return "fk"
    return "direct"


def _is_fk(field) -> bool:
    """
    Return ``True`` if *field* is a ``ForeignKey`` or ``OneToOneField``.

    Used to decide whether a sub-model field needs a ``_detail`` segment
    in its column key.
    """
    from django.db import models as dm
    return isinstance(field, (dm.ForeignKey, dm.OneToOneField))


def _derive_cell_type(field) -> str:
    """
    Map a concrete Django model field to a frontend ``cell_type`` string.

    Precedence:
    - ``BooleanField``                               → ``"boolean"``
    - ``DateField`` / ``DateTimeField``              → ``"date"``
    - Any numeric field (int/decimal/float variants) → ``"number"``
    - Everything else (text, UUID, email, …)        → ``"textbox"``
    """
    from django.db import models as dm
    if isinstance(field, dm.BooleanField):
        return "boolean"
    if isinstance(field, (dm.DateField, dm.DateTimeField)):
        return "date"
    if isinstance(
        field,
        (
            dm.IntegerField, dm.PositiveIntegerField,
            dm.PositiveSmallIntegerField, dm.SmallIntegerField,
            dm.BigIntegerField, dm.DecimalField, dm.FloatField,
        ),
    ):
        return "number"
    return "textbox"


def _derive_content_type_label(model_class) -> str:
    """
    Derive the ``"app_label.model_name"`` string from a model class.

    Used when ``content_type_label`` is not explicitly passed to
    ``ModelTableConfigGenerator.generate_and_register``.
    """
    return f"{model_class._meta.app_label}.{model_class._meta.model_name}"

