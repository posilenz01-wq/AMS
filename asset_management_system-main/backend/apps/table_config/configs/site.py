"""
Site table configuration.

Imported (side-effect) from TableConfigConfig.ready().

Column key format for FK fields: <field>_detail.<leaf>
visible_by_default uses bare field names (field_path = field.name for root fields).
"""
from django.apps import apps

from apps.table_config.registry import ColumnConfig
from apps.table_config.services.model_generator import ModelTableConfigGenerator


def _build():
    Site = apps.get_model("master", "Site")

    ModelTableConfigGenerator.generate_and_register(
        model_class=Site,
        name="site",
        label="Site",

        # -----------------------------------------------------------------------
        # Fields to skip on the root model (additive to global defaults:
        # id, company, is_deleted, lft, rght, tree_id, level, custom_fields, history)
        # -----------------------------------------------------------------------
        exclude_fields={},

        # -----------------------------------------------------------------------
        # Columns visible on the initial table load (all others hidden by default).
        # -----------------------------------------------------------------------
        visible_by_default={
            "name",
            "city",
            "country",
            "state",
            "zip_code",
            "created_at",
        },

        # -----------------------------------------------------------------------
        # Post-generation column patches — keyed by the generated column key.
        # -----------------------------------------------------------------------
        column_patches={
            "country_detail.name":    {"label": "Country"},
            "state_detail.name":      {"label": "State"},
            "address_line1":          {"visible": False},
            "address_line2":          {"visible": False},
            "updated_at":             {"label": "Updated At", "visible": False},
            "created_by_detail.name": {"label": "Created By", "visible": False},
            "updated_by_detail.name": {"label": "Updated By", "visible": False},
        },

        # -----------------------------------------------------------------------
        # Extra columns — annotation / computed fields the generator cannot derive.
        # -----------------------------------------------------------------------
        extra_columns=[
            ColumnConfig(
                key="location_count",
                label="Location Count",
                order=9000,
                cell_type="number",
                sort_key="location_count",
                filter_key="location_count",
                filter_type="number",
                filter_config={"operators": ["exact", "gte", "lte"]},
                visible=False,
                relation_type="annotation",
            ),
        ],
    )


_build()
