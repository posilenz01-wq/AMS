from django.db import models
# Content Type
from django.contrib.contenttypes.models import ContentType
from django.db.models import Prefetch

from django.utils.translation import gettext_lazy as _


class SystemFieldMixin:

    @classmethod
    def get_system_fields(cls)-> dict:
        """
        Return a dict of system (non-custom) field values for this instance, keyed by field name.

        Example return value:
        {
            "asset_name": {
                "slug": "asset_name",
                "is_hidden": False,
                "is_mandatory": True,   # This will be fetched from the Model field definition 
            }
        }

        Note: This method assumes that the concrete model's fields are named
        according to the slugs defined in SYSTEM_FIELD_DEFINITIONS. If there
        are discrepancies, additional mapping logic may be needed.
        """

        from apps.core.utils.model_mapper import GLOBAL_CF_SYSTEM_FIELDS

        excluded_fields = set(GLOBAL_CF_SYSTEM_FIELDS)
        excluded_fields |= set(getattr(cls, "SYSTEM_FIELD_EXCLUSIONS", []))

        # Build a lookup from SYSTEM_FIELD_DEFINITIONS so is_mandatory / is_hidden
        # declared there take precedence over what the DB schema implies.
        field_def_lookup: dict = {
            fd["slug"]: fd
            for fd in getattr(cls, "SYSTEM_FIELD_DEFINITIONS", [])
            if isinstance(fd, dict) and "slug" in fd
        }

        system_fields = {}

        for field in cls._meta.get_fields():
            
            # Skip reverse relations
            if field.auto_created and not field.concrete:
                continue

            # Skip globally excluded
            if field.name in excluded_fields:
                continue

            slug = field.name
            fd = field_def_lookup.get(slug, {})

            # Prefer explicitly declared values; fall back to DB schema inference.
            is_mandatory = fd.get("is_mandatory", field.null is False)
            is_hidden = fd.get("is_hidden", False)

            value = getattr(cls, slug, None)
            system_fields[slug] = {
                "slug": slug,
                "is_hidden": is_hidden,
                "is_mandatory": is_mandatory,
                "value": value,
            }

        if hasattr(cls, "get_nested_system_fields"):
            nested_mappings = cls.get_nested_system_fields()
            system_fields.update(nested_mappings)
            
        return system_fields
    
    @classmethod
    def get_nested_system_fields(cls) -> dict:

        """
        Return a dict of nested system field values for this instance, keyed by field name.

        This is for system fields that are not directly on the model but are related
        via ForeignKey or OneToOne relationships. The concrete model should override
        this method to provide the necessary logic to fetch these nested fields.

        Example return value:
        {
            "manufacturer": {
                "slug": "manufacturer",
                "is_hidden": False,
                "is_mandatory": True,
                "value": {
                    "name": "ACME Corp",
                    "country": "USA"
                }
            }
        }
        """
        return {}

class CustomFieldModelMixin(SystemFieldMixin, models.Model):
    """
    Abstract mixin that adds a ``custom_field_data`` JSON field to a target model.

    Apply this to models that support custom field input:
        - assets.Asset
        - assets.*TransferRequest
        - assets.*DisposalRequest
        - audits.AuditRequest   (future phase)

    JSON format
    -----------
    {
        "<slug>": <value>,
        "purchase_year": 2024,
        "category": "<ListMasterOption UUID>",
        "tags": ["<uuid1>", "<uuid2>"]
    }

    Value encodings by field_type
    -----------------------------
    textbox / multiline_text / email        → str
    numeric                                 → int
    decimal                                 → float
    date                                    → "YYYY-MM-DD" string
    choices (single_select / radio_button)  → str  (ListMasterOption UUID)
    multi_choices (multi_select/checkboxes) → list[str]  (ListMasterOption UUIDs)

    Notes
    -----
    - Keys are the human-readable ``slug`` of each ``CustomFieldDefinition``
      (e.g. ``"purchase_year"``), NOT the UUID primary key.
      Slugs are stable, unique per company+content_type, and used directly
      as JSONField key paths in ORM filters (``custom_fields__purchase_year``).
    - Choice option references remain UUID strings so renamed options do not
      corrupt stored data.
    - Fields absent from the JSON are treated as not provided (not as null).
    - Validation against CustomFieldDefinition rules (mandatory, type
      constraints, etc.) must be performed in the serializer layer of the
      target model.
    """

    # Override in the concrete model to declare system (non-custom) fields.
    # Each entry is a dict with keys:
    #   slug          (str)  — machine name; used to look up SystemFieldVisibility overrides
    #   label         (str)  — human-readable field label
    #   hint_text     (str, optional)  — descriptor shown below the UI control
    #   section       (str, optional)  — groups fields into named sections (default: "default")
    #   section_order (int, optional)  — ordering of that section (default: 0)
    # Example:
    #   SYSTEM_FIELD_DEFINITIONS = [
    #       {"slug": "asset_name", "label": "Asset Name",
    #        "hint_text": "Asset Name used in AMS", "section": "default", "section_order": 0},
    #   ]

    CUSTOM_FIELD_ENABLED: bool = True  # Set to False on models that should not accept custom fields.
    
    SYSTEM_FIELD_DEFINITIONS: list = []  # Override in concrete model to declare system fields for form schema generation.
    SYSTEM_FIELD_EXCLUSIONS: list[str] = []  # Override in concrete model to completely remove fields from the form schema.

    custom_fields = models.JSONField(
        default=dict,
        blank=True,
        help_text="Stores custom field values keyed by CustomFieldDefinition slug.",
        verbose_name=_("Custom Field Data"),
    )

    class Meta:
        abstract = True

    @classmethod
    def get_system_field_visibility(cls) -> dict:
        """
        Return the visibility and mandatory configuration for this model's
        system (non-custom) fields as stored in SystemFieldVisibility.

        Usage
        -----
        Call from a serializer or view to hydrate the frontend field config::

            visibility = Asset.get_system_field_visibility()
            # → {
            #     "reason":   {"is_hidden": False, "is_mandatory": True, "system_defined": True},
            #     "condition": {"is_hidden": True,  "is_mandatory": False, "system_defined": True},
            #   }

        Fields absent from the result have no explicit override — the
        consumer should apply the default behaviour (visible, not mandatory).

        Parameters
        ----------

        Returns
        -------
        dict[str, dict]  —  ``{slug: {"is_hidden": bool, "is_mandatory": bool, "system_defined": True}}``
        """
        # Inline import to avoid circular dependency at module load time.
        from apps.custom_forms.models import SystemFieldVisibility
        
        ct = ContentType.objects.get_for_model(cls)
        records = SystemFieldVisibility.objects.filter(content_type=ct)
        return {
            r.slug: {
                "is_hidden": r.is_hidden,
                "is_mandatory": r.is_mandatory,
                "system_defined": True
                }
            for r in records
        }

    @classmethod
    def get_hidden_system_field_slugs(cls) -> set:
        """
        Slugs of the system fields switched off in Custom Forms › Standard Fields
        (``SystemFieldVisibility.is_hidden=True``) for this model, e.g.
        ``{"description", "purchase_info.invoice_number", "warranties[*].amc_vendor"}``.
        One query: callers building several mappings fetch it once and pass it on.

        Mandatory fields can never be hidden (serializer, ``clean()`` and the sync
        service all enforce it); they are filtered out here too so a stray row can
        never drop a required column.
        """
        from apps.custom_forms.models import SystemFieldVisibility

        ct = ContentType.objects.get_for_model(cls)
        return set(
            SystemFieldVisibility.objects.filter(
                content_type=ct,
                is_hidden=True,
                is_mandatory=False,
            ).values_list("slug", flat=True)
        )

    @classmethod
    def exclude_hidden_system_fields(cls, exclusions, hidden_slugs=None) -> list:
        """
        Extend a ``get_bu_field_exclusions()`` / ``get_workflow_field_exclusions()``
        list with this model's own system fields hidden in Custom Forms ›
        Standard Fields, so they are neither bulk-upload template columns nor
        workflow fields.

        Exclusions are matched against the model's own field names, so only the
        top-level slugs apply (e.g. ``"description"``). Hidden nested slugs
        (``"purchase_info.invoice_number"``) are dropped by the parent model's
        nested mappings, which build keys in the same format.

        ``hidden_slugs``: the ``get_hidden_system_field_slugs()`` result when the
        caller has already fetched it; fetched here when ``None``.
        """
        if hidden_slugs is None:
            hidden_slugs = cls.get_hidden_system_field_slugs()
        names = {slug for slug in hidden_slugs if "." not in slug}
        return list(exclusions) + sorted(names.difference(exclusions))

    @classmethod
    def get_cf_wf_field_mappings(cls):

        from apps.core.utils.model_mapper import ModelFieldMapper
        mappings = ModelFieldMapper.get_entity_cf_field_mapping(cls)
        if hasattr(cls, "get_cf_wf_nested_field_mappings"):
            nested_mappings = cls.get_cf_wf_nested_field_mappings()
            mappings.update(nested_mappings)
        return mappings

    @classmethod
    def get_cf_wf_nested_field_mappings(cls):
        
        return {}

    @classmethod
    def get_cf_wf_field_exclusions(cls):
        # All the hidden fields of custom forms should be excluded
        from apps.custom_forms.models import CustomFieldDefinition

        # get the content_type of the model 
        content_type = ContentType.objects.get_for_model(cls)

        # filter the hidden fields of custom forms for the content_type
        hidden_field_objs = CustomFieldDefinition.objects.filter(
            content_type=content_type,
            is_hidden=True
        )

        #  return only the list of slugs of the hidden fields
        return [field.slug for field in hidden_field_objs]

    @classmethod
    def get_cf_bu_field_mappings(cls):
        
        from apps.core.utils.model_mapper import BUModelFieldMapper
        mappings = BUModelFieldMapper.get_entity_cf_field_mapping(cls)
        if hasattr(cls, "get_cf_bu_nested_field_mappings"):
            nested_mappings = cls.get_cf_bu_nested_field_mappings()
            mappings.update(nested_mappings)
        return mappings

    @classmethod
    def get_cf_bu_nested_field_mappings(cls):
        
        return {}

    @classmethod
    def get_cf_bu_field_exclusions(cls):
        # All the hidden fields of custom forms should be excluded

        from apps.custom_forms.models import CustomFieldDefinition

        # get the content_type of the model 
        content_type = ContentType.objects.get_for_model(cls)

        # filter the hidden fields of custom forms for the content_type
        hidden_field_objs = CustomFieldDefinition.objects.filter(
            content_type=content_type,
            is_hidden=True
        )

        #  return only the list of slugs of the hidden fields
        return [field.slug for field in hidden_field_objs]
    

    # -----------------------------------------------------------------------
    # Instance-level R/W helpers for the custom_fields JSONField
    # -----------------------------------------------------------------------

    def get_cf_value(self, slug: str, default=None):
        """
        Return the stored value for ``slug`` (a ``CustomFieldDefinition`` slug),
        or ``default`` when the key is absent.

        Pure in-memory lookup — no DB access.

        Parameters
        ----------
        slug : str
            Slug of the ``CustomFieldDefinition``.
        default :
            Value returned when the key is not present.
        """
        return self.custom_fields.get(slug, default)

    def set_cf_value(
        self,
        slug: str,
        value,
        *,
        replace: bool = True,
        save: bool = False,
    ) -> None:
        """
        Set ``value`` for a single custom field.

        Parameters
        ----------
        slug : str
            Slug of the ``CustomFieldDefinition``.
        value :
            Raw value to store (must match the field's ``field_type`` encoding).
        replace : bool
            When ``False``, skip the write if the key already has a value.
            Default: ``True``.
        save : bool
            When ``True``, immediately persist the change via
            ``save_custom_fields()``.  Caller is responsible for wrapping in
            ``transaction.atomic()`` when needed.  Default: ``False``.
        """
        if not replace and slug in self.custom_fields:
            return
        data = dict(self.custom_fields)
        data[slug] = value
        self.custom_fields = data
        if save:
            self.save_custom_fields()

    def set_cf_values(
        self,
        data: dict,
        *,
        replace: bool = True,
        save: bool = False,
    ) -> None:
        """
        Batch-set multiple custom field values in one operation.

        Parameters
        ----------
        data : dict
            ``{slug: value}`` mapping.
        replace : bool
            When ``False``, existing keys are not overwritten.
            Default: ``True``.
        save : bool
            When ``True``, immediately persist via ``save_custom_fields()``.
            Default: ``False``.
        """
        merged = dict(self.custom_fields)
        for slug, value in data.items():
            if not replace and slug in merged:
                continue
            merged[slug] = value
        self.custom_fields = merged
        if save:
            self.save_custom_fields()

    def clear_cf_value(self, slug: str, *, save: bool = False) -> None:
        """
        Remove a single custom field key.  A no-op when the key is absent.

        Parameters
        ----------
        slug : str
            Slug of the ``CustomFieldDefinition`` to remove.
        save : bool
            When ``True``, immediately persist via ``save_custom_fields()``.
            Default: ``False``.
        """
        if slug not in self.custom_fields:
            return
        data = dict(self.custom_fields)
        del data[slug]
        self.custom_fields = data
        if save:
            self.save_custom_fields()

    def clear_cf_values(self, slugs: list, *, save: bool = False) -> None:
        """
        Remove multiple custom field keys in one operation.

        Keys absent from ``custom_fields`` are silently ignored.

        Parameters
        ----------
        slugs : list[str]
            Slugs of ``CustomFieldDefinition`` records to remove.
        save : bool
            When ``True``, immediately persist via ``save_custom_fields()``.
            Default: ``False``.
        """
        data = dict(self.custom_fields)
        for slug in slugs:
            data.pop(slug, None)
        self.custom_fields = data
        if save:
            self.save_custom_fields()

    def save_custom_fields(self) -> None:
        """
        Persist only the ``custom_fields`` column with a targeted UPDATE.

        Equivalent to ``self.save(update_fields=["custom_fields"])`` — avoids
        touching unrelated columns or bumping ``updated_at`` on other fields.

        Wrap the call-site in ``transaction.atomic()`` from
        ``apps.multi_tenancy`` when the write must be atomic with other
        operations::

            from apps.multi_tenancy import transaction

            with transaction.atomic():
                asset.set_cf_values(payload)
                asset.save_custom_fields()
        """
        self.save(update_fields=["custom_fields"])


def _parse_slug_notation(slug: str) -> tuple:
    """
    Derive structured path metadata from a system field slug.

    Notation rules
    --------------
    ``"warranties[*].amc_vendor"``
        → parent_node = "warranties", leaf_node = "amc_vendor", node_type = "list"

    ``"purchase_info.invoice_number"``
        → parent_node = "purchase_info", leaf_node = "invoice_number", node_type = "object"

    ``"asset_tag"``
        → parent_node = None, leaf_node = "asset_tag", node_type = None

    Returns
    -------
    tuple[str | None, str, str | None]
        (parent_node, leaf_node, node_type)
    """
    if "[*]." in slug:
        parent_node, leaf_node = slug.split("[*].", 1)
        return parent_node, leaf_node, "list"
    if "." in slug:
        parent_node, leaf_node = slug.split(".", 1)
        return parent_node, leaf_node, "object"
    return None, slug, None


class CustomFieldSchemaMixin:

    @classmethod
    def get_form_schema(cls, include_options: bool = False) -> dict:
        """
        Build the complete dynamic form schema for add / edit of this entity.

        Returns a dict with two top-level keys:

        ``system_sections``
            Ordered list of grouped native-field sections.  Static metadata
            (slug, label, hint_text, grouping) comes from ``SYSTEM_FIELD_DEFINITIONS``
            defined on the concrete model; ``is_hidden`` and ``is_mandatory``
            are merged in from ``SystemFieldVisibility`` DB records so tenants
            can override defaults at run-time.

        ``custom_sections``
            Ordered list of tenant-defined custom sections, each containing its
            active custom field definitions.  ``choices`` fields include
            ``list_master_detail`` with the list master id and name.

        Usage
        -----
        ::

            schema = Asset.get_form_schema()
            # → {
            #     "system_sections": [
            #         {
            #             "name": "default",
            #             "order": 0,
            #             "fields": [
            #                 {
            #                     "slug": "asset_name",
            #                     "label": "Asset Name",
            #                     "hint_text": "Asset Name used in AMS",
            #                     "is_hidden": False,
            #                     "is_mandatory": True,
            #                     "system_defined": True,
            #                 }
            #             ]
            #         }
            #     ],
            #     "custom_sections": [
            #         {
            #             "id": "...",
            #             "name": "Acquisition Info",
            #             "order": 0,
            #             "fields": [
            #                 {
            #                     "id": "...",
            #                     "slug": "purchase_ref",
            #                     "label": "Purchase Reference",
            #                     "hint_text": "Purchase Info",
            #                     "field_type": "textbox",
            #                     "is_mandatory": False,
            #                     "system_defined": False,
            #                     "order": 0,
            #                     "default_value": None,
            #                     "validation_rules": [{"max_length": 100}],
            #                     "render_type": None,
            #                     "list_master_id": None,
            #                     "list_master_detail": {"id": "...", "name": "..."},
            #                 }
            #             ]
            #         }
            #     ]
            # }

        Notes
        -----
        - Executed in **2 DB queries**: one for system field visibility overrides
          and one for sections + fields + list_master via ``prefetch_related``.
        - Soft-deleted records are excluded automatically by the model's
          ``CompanyManager``.
        - Tenant isolation is handled automatically by ``CompanyManager``.
        - Define ``SYSTEM_FIELD_DEFINITIONS`` on the concrete model to populate
          ``system_sections``; an empty list produces ``"system_sections": []``.
        """
        from apps.custom_forms.models import (
            CustomFieldDefinition,
            CustomSection,
            SystemFieldVisibility,
        )
        
        ct = ContentType.objects.get_for_model(cls)

        # --- system sections ----------------------------------------------
        # Tenant overrides from DB, keyed by slug.
        visibility_overrides = {
            r.slug: {"slug": r.slug, "is_hidden": r.is_hidden, "is_mandatory": r.is_mandatory, "system_defined": True, }
            for r in SystemFieldVisibility.objects.filter(content_type=ct)
        }

        # Walk SYSTEM_FIELD_DEFINITIONS and group into ordered section buckets.
        _section_map: dict[str, dict] = {}
        for field_def in visibility_overrides.values():
            section_name = field_def.get("section", "default")
            section_order = field_def.get("section_order", 0)
            if section_name not in _section_map:
                _section_map[section_name] = {
                    "name": section_name,
                    "order": section_order,
                    "fields": [],
                }
            slug = field_def["slug"]
            override = visibility_overrides.get(slug, {})
            parent_node, leaf_node, node_type = _parse_slug_notation(slug)
            _section_map[section_name]["fields"].append({
                "slug": slug,
                "label": field_def.get("label"),
                "hint_text": field_def.get("hint_text", ""),
                "is_hidden": override.get("is_hidden", False),
                "is_mandatory": override.get("is_mandatory", False),
                "system_defined": True,
                "parent_node": parent_node,
                "leaf_node": leaf_node,
                "node_type": node_type,
            })

        system_sections = sorted(
            _section_map.values(), key=lambda s: (s["order"], s["name"])
        )

        # --- custom sections + fields + list options ----------------------
        # Single prefetch tree: sections → fields → list_master → options.
        # to_attr keeps active-only slices without touching the default manager.
        active_fields_qs = (
            CustomFieldDefinition.objects
            .filter(content_type=ct)
            .select_related("list_master")
            .order_by("order", "label")
        )
        if include_options:
            from apps.custom_forms.models import ListMasterOption
            active_fields_qs = active_fields_qs.prefetch_related(
                Prefetch(
                    "list_master__options",
                    queryset=ListMasterOption.objects.order_by("order", "label"),
                )
            )
        sections_qs = (
            CustomSection.objects
            .filter(content_type=ct)
            .prefetch_related(
                Prefetch("fields", queryset=active_fields_qs, to_attr="active_fields"),
            )
            .order_by("order", "name")
        )

        custom_sections = []
        for section in sections_qs:
            fields = []
            for field in section.active_fields:  # type: ignore[attr-defined]
                list_master_detail = None
                if field.list_master_id:  # type: ignore[attr-defined]
                    list_master_detail = {
                        "id": str(field.list_master.id),
                        "name": field.list_master.name,
                    }
                    if include_options:
                        list_master_detail["options"] = [
                            {"id": str(opt.id), "label": opt.label}
                            for opt in field.list_master.options.all()
                        ]
                options_url = None
                if field.list_master_id and not include_options:  # type: ignore[attr-defined]
                    options_url = f"/api/v1/custom-forms/list-masters/{field.list_master_id}/options/dropdown/"
                fields.append({
                    "id": str(field.id),
                    "slug": field.slug,
                    "label": field.label,
                    "hint_text": field.hint_text,
                    "field_type": field.field_type,
                    "is_mandatory": field.is_mandatory,
                    "system_defined": False,
                    "order": field.order,
                    "validation_rules": field.validation_rules,
                    "render_type": field.render_type,
                    "list_master_id": str(field.list_master_id) if field.list_master_id else None,  # type: ignore[attr-defined]
                    "list_master_detail": list_master_detail,
                    "options_url": options_url,
                })
            custom_sections.append({
                "id": str(section.id),
                "name": section.name,
                "order": section.order,
                "fields": fields,
            })

        return {
            "system_sections": system_sections,
            "custom_sections": custom_sections,
        }


# ---------------------------------------------------------------------------
# Custom Field Type → Django Filter mapping
# ---------------------------------------------------------------------------

import django_filters as _django_filters
from django_filters.rest_framework import BaseInFilter as _BaseInFilter


def _build_cf_filter_map() -> dict:
    # Inline import to avoid a module-load circular dependency.
    from apps.custom_forms.models import CFFieldType
    return {
        CFFieldType.TEXTBOX:        (_django_filters.CharFilter,            {"lookup_expr": "icontains"}),
        CFFieldType.MULTILINE_TEXT: (_django_filters.CharFilter,            {"lookup_expr": "icontains"}),
        CFFieldType.EMAIL:          (_django_filters.CharFilter,            {"lookup_expr": "icontains"}),
        CFFieldType.NUMERIC:        (_django_filters.RangeFilter,           {}),
        CFFieldType.DECIMAL:        (_django_filters.RangeFilter,           {}),
        CFFieldType.DATE:           (_django_filters.DateFromToRangeFilter, {}),
        # CFFieldType.DATETIME:       (_django_filters.DateTimeFromToRangeFilter, {}),  # Not implemented Yet, Planned for future phase
        CFFieldType.CHOICES:        (_django_filters.UUIDFilter,            {"lookup_expr": "exact"}),
        # MULTI_CHOICES stores a list of UUID strings in the JSON field.
        # BaseInFilter parses comma-separated input; __contains (PostgreSQL @>)
        # checks that the stored array contains ALL supplied UUIDs.
        CFFieldType.MULTI_CHOICES:  (_BaseInFilter,                         {"lookup_expr": "in"}),
    }


class CustomFormFilterMixin:    # if you dont use runtime filter's or ordering then you can use this mixin in your filter class. Either this or that wch depends on cf=true query params
    """
    Mixin for ``django_filters.FilterSet`` subclasses whose model uses
    ``CustomFieldModelMixin``.

    Must be listed **before** ``django_filters.FilterSet`` in the MRO so that
    ``__init__`` calls ``_inject_custom_field_filters`` during FilterSet
    initialisation::

        class AssetFilter(CustomFormFilterMixin, django_filters.FilterSet):
            ...

    Injected filter names follow the pattern ``cf__<slug>``.
    The underlying DB lookup targets the ``custom_fields`` JSONField keyed by
    the definition's UUID primary key (not the slug).

    Field-type mapping
    ------------------
    TEXTBOX / MULTILINE_TEXT / EMAIL → CharFilter(icontains)
    NUMERIC / DECIMAL                → RangeFilter  (_min / _max suffixes)
    DATE                             → DateFromToRangeFilter (_after / _before)
    DATETIME                         → DateTimeFromToRangeFilter (_after / _before)
    CHOICES                          → UUIDFilter(exact)
    MULTI_CHOICES                    → BaseInFilter(in)  – comma-separated UUIDs

    Customisation
    -------------
    Override ``CUSTOM_FIELD_TYPE_FILTER_MAP`` on the subclass to replace the
    mapping for specific field types without touching the mixin.

    .. caution:: Ordering fields MUST be declared in the FilterSet, not the ViewSet

        ``_inject_custom_field_ordering`` merges custom-field ordering entries
        into any ``OrderingFilter`` it finds inside **this FilterSet**.  It has
        no visibility into ``ordering_fields`` declared on a ViewSet.

        If ordering fields are defined on the ViewSet::

            # ❌ WRONG — mixin cannot see or merge these
            class AssetViewSet(ModelViewSet):
                filter_backends = [..., filters.OrderingFilter, DjangoFilterBackend]
                ordering_fields = ["asset_name", "created_at"]

        The ViewSet's ``filters.OrderingFilter`` backend operates on ``?ordering=``
        independently of ``DjangoFilterBackend``.  Custom-field ordering from
        this mixin ends up on a **separate param** (``?cf_ordering=``), and when
        both params are sent simultaneously the last backend to run overwrites
        the ordering applied by the first — one of them is silently discarded.

        Instead, move all ordering fields into a static ``OrderingFilter`` on
        the FilterSet class::

            # ✅ CORRECT — mixin merges these with cf__<slug> entries
            class AssetFilter(CustomFormFilterMixin, django_filters.FilterSet):
                ordering = django_filters.OrderingFilter(
                    fields=[
                        "asset_name",
                        "created_at",
                        "purchase_value",
                        # ... all system ordering fields ...
                    ]
                )

        And remove ``filters.OrderingFilter`` from ``filter_backends`` and
        ``ordering_fields`` from the ViewSet entirely::

            class AssetViewSet(ModelViewSet):
                filter_backends = [..., DjangoFilterBackend]   # OrderingFilter removed
                # ordering_fields no longer declared here
                filterset_class = AssetFilter

        With this setup ``_inject_custom_field_ordering`` merges the static
        entries and the dynamic ``cf__<slug>`` entries into **one**
        ``OrderingFilter`` under the same param name (``?ordering=``), so
        consumers use a single param for both system and custom field ordering::

            ?ordering=asset_name,-cf__purchase_year
    """

    # Populated lazily on first FilterSet instantiation to avoid import-time
    # circular dependency issues. Subclasses may override with a full dict.
    CUSTOM_FIELD_TYPE_FILTER_MAP: dict | None = None

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._inject_custom_field_filters()
        self._inject_custom_field_ordering()

    @staticmethod
    def get_cf_filter_name(slug: str) -> str:

        """
        Utility to get the filter name for a given custom field slug.

        Example usage:

            filter_name = AssetFilter.get_cf_filter_name("purchase_ref")
            # → "cf__purchase_ref"

        Parameters
        ----------
        slug : str
            The slug of the custom field definition.

        Returns
        -------
        str
            The corresponding filter name in the FilterSet.
        """
        return f"cf__{slug}"

    def _inject_custom_field_filters(self) -> None:
        """
        Dynamically add a filter for every visible ``CustomFieldDefinition``
        that belongs to this FilterSet's model.

        Called from ``__init__`` after ``super().__init__()`` completes, so
        the FilterSet is fully initialised before filters are injected.

        Guards
        ------
        - Exits immediately if the model is ``None`` or does not declare
          ``CUSTOM_FIELD_ENABLED = True``, so FilterSets whose models do not
          participate in custom forms are unaffected.
        - Fields with ``is_hidden=True`` are excluded — they are invisible to
          users and should not be queryable via the API.

        Filter map caching
        ------------------
        ``CUSTOM_FIELD_TYPE_FILTER_MAP`` is built once via ``_build_cf_filter_map()``
        and cached on the **class** (not the instance) so the mapping dict is
        constructed only on the first request, not on every FilterSet
        instantiation.

        Naming & DB lookup
        ------------------
        Each injected filter is registered under the key ``cf__<slug>`` (see
        ``get_cf_filter_name``).  The underlying ``field_name`` targets
        ``custom_fields__<definition.pk>`` — a JSONField key lookup — because
        the ``custom_fields`` JSON is keyed by the ``CustomFieldDefinition``
        UUID primary key, not by the human-readable slug.

        Parent back-reference
        ---------------------
        ``filter_instance.parent`` is set to ``self`` (the FilterSet instance)
        after construction.  Statically declared filters receive this
        back-reference automatically via the ``FilterSetMetaclass``; dynamically
        injected filters do not, so it must be assigned manually.  Without it,
        any filter that internally reads ``self.parent.request`` or
        ``self.parent.queryset`` would raise an ``AttributeError`` at query time.

        Tenant isolation
        ----------------
        ``CustomFieldDefinition.objects`` uses ``CompanyManager``, which scopes
        the queryset to the current tenant automatically via thread-local
        company context — no explicit company filter is needed here.
        """
        model = self._meta.model  # type: ignore[attr-defined]
        if model is None or not getattr(model, "CUSTOM_FIELD_ENABLED", False):
            return

        filter_map = self.__class__.CUSTOM_FIELD_TYPE_FILTER_MAP
        if filter_map is None:
            filter_map = _build_cf_filter_map()
            self.__class__.CUSTOM_FIELD_TYPE_FILTER_MAP = filter_map

        from apps.custom_forms.models import CustomFieldDefinition

        ct = ContentType.objects.get_for_model(model)
        # CompanyManager scopes definitions to the current tenant automatically.
        definitions = CustomFieldDefinition.objects.filter(
            content_type=ct,
            is_hidden=False,
        )

        for definition in definitions:
            entry = filter_map.get(definition.field_type)
            if entry is None:
                continue

            filter_cls, extra_kwargs = entry
            filter_name = self.get_cf_filter_name(definition.slug)
            # JSON is keyed by slug — maps directly to JSONField key path.
            field_name = f"custom_fields__{definition.slug}"

            filter_instance = filter_cls(
                field_name=field_name,
                label=definition.label,
                **extra_kwargs,
            )
            filter_instance.parent = self
            self.filters[filter_name] = filter_instance     # type: ignore[attr-defined]

    def _inject_custom_field_ordering(self) -> None:
        """
        Dynamically register (or extend) an ``OrderingFilter`` that exposes all
        visible custom fields as ordering options.

        Merge behaviour
        ---------------
        If the FilterSet subclass already declares a static ``OrderingFilter``
        (e.g. ``ordering = django_filters.OrderingFilter(fields=[...])``) the
        dynamic custom-field entries are **merged into that same filter** rather
        than creating a second one.  This is critical because Django's
        ``QuerySet.order_by()`` **replaces** — it does not accumulate — so two
        separate ``OrderingFilter`` instances would cause the second one to
        silently discard the ordering applied by the first.

        The merge works as follows:

        1. Scan ``self.filters`` for the first existing ``OrderingFilter``
           instance (inserted by ``FilterSetMetaclass`` before
           ``_inject_custom_field_ordering`` runs).
        2. Collect its declared fields, then delete it from ``self.filters``.
        3. Build the custom-field entries (``cf__<slug>`` → ``custom_fields__<pk>``).
        4. Re-register a single merged ``OrderingFilter`` under the same key
           that was found (preserving the subclass's chosen param name), or
           under ``"cf_ordering"`` when no static filter exists.

        Query parameter
        ---------------
        When no static filter exists the injected filter is accessible as::

            ?cf_ordering=cf__purchase_year          # ascending
            ?cf_ordering=-cf__purchase_year         # descending
            ?cf_ordering=cf__expiry_date,-cf__cost  # multi-column

        When a static ``OrderingFilter`` already exists under a key (e.g.
        ``"ordering"``), that same key is reused so the subclass's declared
        param name is preserved and consumers see a unified ordering param::

            ?ordering=asset_name,-cf__purchase_year

        Interaction with DRF ``filters.OrderingFilter`` in ``filter_backends``
        -----------------------------------------------------------------------
        This mixin operates **inside** ``DjangoFilterBackend``.  Many views
        also declare ``filters.OrderingFilter`` (DRF's backend) in
        ``filter_backends`` alongside ``ordering_fields``.  These are on
        **separate query params**:

        - DRF backend reads ``?ordering=<system_field>`` from ``ordering_fields``
          declared on the ViewSet.
        - This mixin's filter reads ``?cf_ordering=cf__<slug>`` (or whatever
          the merged key is) through ``DjangoFilterBackend``.

        Because they act on different params they **do not conflict in normal
        use**.  The only edge case is when a client sends **both** params in the
        same request — Django's ``order_by()`` replaces on each call, so
        whichever backend runs **last** in ``filter_backends`` wins.

        To support custom-field ordering through the **same** ``?ordering=``
        param as system fields, extend the ViewSet's ``ordering_fields`` and
        add the raw ``custom_fields__<pk>`` lookup strings there, or implement
        a custom DRF ``OrderingFilter`` backend that resolves ``cf__<slug>``
        names to their UUIDs.

        Guards
        ------
        - Exits immediately when the model does not declare
          ``CUSTOM_FIELD_ENABLED = True``.
        - Fields with ``is_hidden=True`` are excluded.
        - Returns early without registering any filter when no visible
          definitions exist for the model.

        Tenant isolation
        ----------------
        ``CustomFieldDefinition.objects`` uses ``CompanyManager``, which scopes
        the queryset to the current tenant automatically via thread-local
        company context.
        """
        model = self._meta.model  # type: ignore[attr-defined]
        if model is None or not getattr(model, "CUSTOM_FIELD_ENABLED", False):
            return

        from apps.custom_forms.models import CustomFieldDefinition

        ct = ContentType.objects.get_for_model(model)
        definitions = CustomFieldDefinition.objects.filter(
            content_type=ct,
            is_hidden=False,
        )

        # Map exposed ordering name → DB JSONField key path.
        # e.g. {"cf__purchase_year": "custom_fields__purchase_year", ...}
        cf_fields = {
            self.get_cf_filter_name(definition.slug): f"custom_fields__{definition.slug}"
            for definition in definitions
        }

        if not cf_fields:
            return

        # --- merge with any existing static OrderingFilter -----------------
        # FilterSetMetaclass inserts static filters before __init__ runs, so
        # they are already present in self.filters at this point.
        existing_key: str | None = None
        existing_fields: dict = {}
        for key, f in list(self.filters.items()):  # type: ignore[attr-defined]
            if isinstance(f, _django_filters.OrderingFilter):
                existing_fields = dict(f.fields)  # preserve static choices
                existing_key = key
                del self.filters[key]             # type: ignore[attr-defined]
                break                             # only one OrderingFilter expected

        merged_fields = {**existing_fields, **cf_fields}
        param_name = existing_key or "cf_ordering"

        ordering_filter = _django_filters.OrderingFilter(fields=merged_fields)
        ordering_filter.parent = self
        self.filters[param_name] = ordering_filter  # type: ignore[attr-defined]


# ---------------------------------------------------------------------------
# Serializer mixin for custom-field payload handling
# ---------------------------------------------------------------------------


class CustomFieldDataSerializerMixin:
    """
    DRF ``ModelSerializer`` mixin that wires up custom-field validation and
    read-time expansion for any model that uses ``CustomFieldModelMixin``.

    Usage — Option A (prod-ready, zero config)
    ------------------------------------------
    Inherit before ``serializers.ModelSerializer``; everything is automatic::

        class AssetSerializer(CustomFieldDataSerializerMixin, serializers.ModelSerializer):
            class Meta:
                model = Asset
                fields = "__all__"

    The mixin automatically:

    * Validates ``custom_fields`` on write via
      ``validate_custom_fields_payload`` — type coercion, validation rules,
      hidden-field rejection, and optional mandatory enforcement.
    * Always returns ``custom_fields`` as the raw ``{slug: value}`` dict
      exactly as stored in the DB — suitable for round-trip write/read.
    * Always returns ``custom_fields_detail`` (read-only) as an enriched
      representation — CHOICES resolved to ``{id, label}``; every entry
      annotated with ``slug``, ``label``, ``field_type``, ``hint_text``,
      ``is_mandatory``.

    Usage — Option B (manual wiring)
    ---------------------------------
    Call the service functions directly for full control::

        from apps.custom_forms.services.cf_payload import (
            validate_custom_fields_payload,
            expand_custom_fields_for_read,
        )

        class AssetSerializer(serializers.ModelSerializer):

            def validate_custom_fields(self, data):
                return validate_custom_fields_payload(
                    Asset, data, enforce_mandatory=True
                )

            def to_representation(self, instance):
                ret = super().to_representation(instance)
                ret["custom_fields_detail"] = expand_custom_fields_for_read(
                    Asset, ret.get("custom_fields") or {}
                )
                return ret

    Class-level configuration
    -------------------------
    Override on the serializer subclass to adjust behaviour:

    ``CF_ENFORCE_MANDATORY`` : bool  (default ``False``)
        Raise when a mandatory field is absent.  Set ``True`` on
        create-only serializers; keep ``False`` for partial updates.
    """

    CF_ENFORCE_MANDATORY: bool = False

    def __init__(self, *args, **kwargs):
        """
        Ensure ``custom_fields`` is always present in the serializer's field
        set, regardless of what is declared in ``Meta.fields``.

        DRF builds ``self.fields`` from ``Meta.fields`` before ``__init__``
        returns.  If ``custom_fields`` was omitted (e.g. ``fields = ["name",
        "status"]``), it is injected here as a writable ``JSONField`` so that
        DRF's standard deserialization pipeline processes it — calling
        ``validate_custom_fields`` and placing the result in ``validated_data``
        — without any workaround logic in ``to_internal_value``.

        When ``custom_fields`` is already present (``fields = "__all__"`` or
        explicitly listed), this is a no-op.
        """
        super().__init__(*args, **kwargs)
        if "custom_fields" not in self.fields:  # type: ignore[attr-defined]
            from rest_framework.fields import JSONField as _DRFJSONField

            field = _DRFJSONField(default=dict, required=False)
            self.fields["custom_fields"] = field  # type: ignore[attr-defined]

    def validate_custom_fields(self, data):
        """
        DRF field-level validator — called automatically when ``custom_fields``
        is present in the incoming payload.  Always invoked because ``__init__``
        guarantees ``custom_fields`` is in ``self.fields``.

        ``enforce_mandatory`` is resolved dynamically from the request method:

        * POST   → ``True``  (create: all mandatory fields must be present)
        * PATCH/PUT → ``False`` (update: partial payloads are allowed)

        Falls back to the class-level ``CF_ENFORCE_MANDATORY`` flag when no
        request is available in the serializer context (e.g. tests, shell).
        """
        from apps.custom_forms.services.cf_payload import validate_custom_fields_payload

        model_cls = self.Meta.model  # type: ignore[attr-defined]
        # instance is None on create, set on update (PATCH/PUT).
        enforce_mandatory = self.instance is None  # type: ignore[attr-defined]
        # In bulk-upload mode the task pre-builds the definitions map once and
        # injects it via context to avoid a fresh DB query per row (N+1).
        definitions_map = self.context.get("bulk_cf_get_definitions_map")  # type: ignore[attr-defined]
        return validate_custom_fields_payload(
            model_cls,
            data,
            enforce_mandatory=enforce_mandatory,
            definitions_map=definitions_map,
        )

    def update(self, instance, validated_data):
        """
        Merge incoming ``custom_fields`` into the existing stored dict rather
        than replacing it wholesale.

        Problem with the default DRF behaviour
        ---------------------------------------
        DRF's ``ModelSerializer.update()`` does::

            setattr(instance, "custom_fields", validated_data["custom_fields"])
            instance.save()

        That replaces the entire JSON column.  A PATCH that only carries two
        slugs silently **wipes every other custom field** already on the record::

            # Stored:  {"purchase_year": 2024, "serial_prefix": "SRV-", "warranty_expiry": "2027-06-30"}
            # PATCH:   {"custom_fields": {"purchase_year": 2025}}
            # Result:  {"purchase_year": 2025}   ← serial_prefix and warranty_expiry lost

        Fix
        ---
        Pop ``custom_fields`` from ``validated_data`` *before* calling
        ``super().update()``, then merge via ``instance.set_cf_values()``
        (in-memory, no extra DB hit).  ``super().update()`` → ``instance.save()``
        then persists the already-merged dict together with every other changed
        field in one SQL UPDATE::

            # Stored:  {"purchase_year": 2024, "serial_prefix": "SRV-", "warranty_expiry": "2027-06-30"}
            # PATCH:   {"custom_fields": {"purchase_year": 2025}}
            # Result:  {"purchase_year": 2025, "serial_prefix": "SRV-", "warranty_expiry": "2027-06-30"}

        Clearing a field
        ----------------
        Send ``null`` for the slug to store ``None`` explicitly.  Omitting
        the slug entirely leaves the existing value untouched.

        create() is intentionally not overridden
        -----------------------------------------
        A brand-new instance starts with ``custom_fields = {}``, so the
        default full-assignment from DRF is identical to a merge — no
        existing data can be lost.
        """
        cf_data = validated_data.pop("custom_fields", None)
        if cf_data is not None:
            # Merge in-memory; super().update() → instance.save() persists result.
            instance.set_cf_values(cf_data, replace=True)
        return super().update(instance, validated_data)  # type: ignore[misc]

    def to_representation(self, instance):
        """
        Always expose two custom-field keys in the serialized output,
        regardless of what is declared in ``Meta.fields``:

        ``custom_fields``        — raw ``{slug: value}`` dict as stored in the DB.
        ``custom_fields_detail`` — read-only enriched dict with resolved CHOICES
                                   labels and field metadata (slug, label,
                                   field_type, hint_text, is_mandatory).

        Both fields are force-injected by reading directly from the instance so
        that omitting ``custom_fields`` from ``Meta.fields`` does not silently
        produce an empty ``custom_fields_detail`` or drop ``custom_fields``
        from the response.

        For list serializations (``many=True``) the definitions map is cached on
        the root serializer so ``get_definitions_map`` runs exactly once for the
        entire page rather than once per object (eliminates N+1 on
        ``custom_forms_customfielddefinition`` and ``custom_forms_listmasteroption``).
        """
        ret = super().to_representation(instance)  # type: ignore[misc]
        from apps.custom_forms.services.cf_payload import expand_custom_fields_for_read, get_definitions_map
        from django.contrib.contenttypes.models import ContentType

        raw = instance.custom_fields or {}
        ret["custom_fields"] = raw

        # Cache the definitions map on the root serializer so it is fetched once
        # per .data call instead of once per object in a list.
        root = self.root
        if not hasattr(root, '_cf_definitions_cache'):
            root._cf_definitions_cache = {}

        ct = ContentType.objects.get_for_model(instance.__class__)
        if ct.pk not in root._cf_definitions_cache:
            root._cf_definitions_cache[ct.pk] = get_definitions_map(ct)

        ret["custom_fields_detail"] = expand_custom_fields_for_read(
            instance.__class__, raw, definitions=root._cf_definitions_cache[ct.pk]
        )
        return ret
