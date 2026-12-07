"""
Location table configuration.

Imported (side-effect) from TableConfigConfig.ready().

Column key format for FK fields: <field>_detail.<leaf>
visible_by_default uses bare field names (field_path = field.name for root fields).
"""
from django.apps import apps

from apps.table_config.registry import ColumnConfig
from apps.table_config.services.model_generator import ModelTableConfigGenerator


def _build():
    Location = apps.get_model("master", "Location")

    ModelTableConfigGenerator.generate_and_register(
        model_class=Location,
        name="location",
        label="Location",

        # -----------------------------------------------------------------------
        # Fields to skip on the root model (additive to global defaults:
        # id, company, is_deleted, lft, rght, tree_id, level, custom_fields, history)
        # -----------------------------------------------------------------------
        exclude_fields={
            "address",
            "lft",
            "rght",
            "tree_id",
            "level",
        },

        # -----------------------------------------------------------------------
        # FK display leaf overrides.
        # parent_location is itself a Location — show its full hierarchy path.
        # -----------------------------------------------------------------------
        fk_display_fields={
            "parent_location": "location_hierarchy",
        },

        # -----------------------------------------------------------------------
        # Columns visible on the initial table load (all others hidden by default).
        # -----------------------------------------------------------------------
        visible_by_default={
            "name",
            "location_type",
            "site",
            "parent_location",
            "created_at",
        },

        # -----------------------------------------------------------------------
        # Post-generation column patches — keyed by the generated column key.
        # -----------------------------------------------------------------------
        column_patches={
            "site_detail.name":            {"label": "Site"},
            "parent_location_detail.location_hierarchy": {"label": "Parent Location"},
            "location_type":               {"label": "Location Type"},
            "location_hierarchy":          {"label": "Hierarchy", "visible": False},
            "description":                 {"visible": False},
            "latitude":                    {"visible": False},
            "longitude":                   {"visible": False},
            "updated_at":                  {"label": "Updated At", "visible": False},
            "created_by_detail.name":      {"label": "Created By", "visible": False},
            "updated_by_detail.name":      {"label": "Updated By", "visible": False},
        },

        # -----------------------------------------------------------------------
        # Extra columns — annotation / computed fields the generator cannot derive.
        # -----------------------------------------------------------------------
        extra_columns=[
            ColumnConfig(
                key="child_count",
                label="Sub-Location Count",
                order=9000,
                cell_type="number",
                sort_key="child_count",
                filter_key="child_count",
                filter_type="number",
                filter_config={"operators": ["exact", "gte", "lte"]},
                visible=False,
                relation_type="annotation",
            ),
            ColumnConfig(
                key="asset_count",
                label="Asset Count",
                order=9010,
                cell_type="number",
                sort_key="asset_count",
                filter_key="asset_count",
                filter_type="number",
                filter_config={"operators": ["exact", "gte", "lte"]},
                visible=False,
                relation_type="annotation",
            ),
        ],
    )


_build()
