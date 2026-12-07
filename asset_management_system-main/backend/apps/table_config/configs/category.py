"""
Asset Category table configuration.

Imported (side-effect) from TableConfigConfig.ready().

Column key format for FK fields: <field>_detail.<leaf>
visible_by_default uses bare field names (field_path = field.name for root fields).
"""
from django.apps import apps

from apps.table_config.registry import ColumnConfig
from apps.table_config.services.model_generator import ModelTableConfigGenerator


def _build():
    AssetCategory = apps.get_model("categories", "AssetCategory")

    ModelTableConfigGenerator.generate_and_register(
        model_class=AssetCategory,
        name="asset_category",
        label="Asset Category",

        # -----------------------------------------------------------------------
        # Fields to skip on the root model (additive to global defaults:
        # id, company, is_deleted, lft, rght, tree_id, level, custom_fields, history)
        # -----------------------------------------------------------------------
        exclude_fields={
            "lft",
            "rght",
            "tree_id",
            "level",
        },

        # -----------------------------------------------------------------------
        # Columns visible on the initial table load (all others hidden by default).
        # -----------------------------------------------------------------------
        visible_by_default={
            "name",
            "parent_category",
            "default_depreciation_rate",
            "created_at",
        },

        # -----------------------------------------------------------------------
        # Post-generation column patches — keyed by the generated column key.
        # -----------------------------------------------------------------------
        column_patches={
            "parent_category_detail.name":       {"label": "Parent Category"},
            "category_hierarchy":                {"label": "Hierarchy", "visible": False},
            "default_depreciation_rate":         {"label": "Depreciation Rate (%)"},
            "default_useful_life_years":         {"label": "Useful Life (Years)", "visible": False},
            "default_residual_value_percentage": {"label": "Residual Value (%)", "visible": False},
            "description":                       {"visible": False},
            "updated_at":                        {"label": "Updated At", "visible": False},
            "created_by_detail.name":            {"label": "Created By", "visible": False},
            "updated_by_detail.name":            {"label": "Updated By", "visible": False},
        },

        # -----------------------------------------------------------------------
        # Extra columns — annotation / computed fields the generator cannot derive.
        # -----------------------------------------------------------------------
        extra_columns=[
            ColumnConfig(
                key="child_count",
                label="Sub-Category Count",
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
