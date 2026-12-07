"""
Floor Plan table configuration.

Imported (side-effect) from TableConfigConfig.ready().

Column key format for FK fields: <field>_detail.<leaf>
visible_by_default uses bare field names (field_path = field.name for root fields).
"""
from django.apps import apps

from apps.table_config.services.model_generator import ModelTableConfigGenerator


def _build():
    FloorPlan = apps.get_model("floor_plans", "FloorPlan")

    ModelTableConfigGenerator.generate_and_register(
        model_class=FloorPlan,
        name="floor_plan",
        label="Floor Plan",

        # -----------------------------------------------------------------------
        # Fields to skip on the root model (additive to global defaults:
        # id, company, is_deleted, custom_fields, history)
        # -----------------------------------------------------------------------
        exclude_fields={
            "original_document",
            "preview_document",
            "preview_path",
            "metadata",
            "width",
            "height",
        },

        # -----------------------------------------------------------------------
        # Columns visible on the initial table load (all others hidden by default).
        # -----------------------------------------------------------------------
        visible_by_default={
            "name",
            "description",
            "location",
            "created_at",
        },

        # -----------------------------------------------------------------------
        # FK display leaf overrides.
        # -----------------------------------------------------------------------
        fk_display_fields={
            "location": "location_hierarchy",
        },

        # -----------------------------------------------------------------------
        # Post-generation column patches — keyed by the generated column key.
        # -----------------------------------------------------------------------
        column_patches={
            "location_detail.location_hierarchy": {"label": "Location"},
            "updated_at":             {"label": "Updated At", "visible": False},
            "created_by_detail.name": {"label": "Created By", "visible": False},
            "updated_by_detail.name": {"label": "Updated By", "visible": False},
        },
    )


_build()
