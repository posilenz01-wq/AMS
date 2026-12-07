"""
Vehicle table configuration.

Imported (side-effect) from TableConfigConfig.ready().

Column key format for FK fields: <field>_detail.<leaf>
visible_by_default uses bare field names (field_path = field.name for root fields).
"""
from django.apps import apps

from apps.table_config.services.model_generator import ModelTableConfigGenerator


def _build():
    Vehicle = apps.get_model("rfid", "Vehicle")

    ModelTableConfigGenerator.generate_and_register(
        model_class=Vehicle,
        name="vehicle",
        label="Vehicle",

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
            "registration_number",
            "manufacturer",
            "model",
            "epc_id",
            "created_at",
        },

        # -----------------------------------------------------------------------
        # Post-generation column patches — keyed by the generated column key.
        # -----------------------------------------------------------------------
        column_patches={
            "manufacturer_detail.name": {"label": "Manufacturer", "key": "manufacturer_name"},
            "model_detail.name":        {"label": "Model", "key": "model_name"},
            "description":              {"visible": False},
            "updated_at":               {"label": "Updated At", "visible": False},
            "created_by_detail.name":   {"label": "Created By", "visible": False},
            "updated_by_detail.name":   {"label": "Updated By", "visible": False},
        },
    )


_build()
