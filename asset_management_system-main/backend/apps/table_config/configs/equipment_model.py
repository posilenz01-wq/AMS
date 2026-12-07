"""
Equipment Model table configuration.

Imported (side-effect) from TableConfigConfig.ready().

Column key format for FK fields: <field>_detail.<leaf>
visible_by_default uses bare field names (field_path = field.name for root fields).

Note: The Django model is named ``Model``; the registry slug is ``equipment_model``
to avoid ambiguity.
"""
from django.apps import apps

from apps.table_config.services.model_generator import ModelTableConfigGenerator


def _build():
    EquipmentModel = apps.get_model("master", "Model")

    ModelTableConfigGenerator.generate_and_register(
        model_class=EquipmentModel,
        name="equipment_model",
        label="Equipment Model",

        # -----------------------------------------------------------------------
        # Fields to skip on the root model (additive to global defaults:
        # id, company, is_deleted, lft, rght, tree_id, level, custom_fields, history)
        # -----------------------------------------------------------------------
        exclude_fields={
            "specifications",
        },

        # -----------------------------------------------------------------------
        # Columns visible on the initial table load (all others hidden by default).
        # -----------------------------------------------------------------------
        visible_by_default={
            "name",
            "code",
            "manufacturer",
            "created_at",
        },

        # -----------------------------------------------------------------------
        # Post-generation column patches — keyed by the generated column key.
        # -----------------------------------------------------------------------
        column_patches={
            "manufacturer_detail.name": {"label": "Manufacturer", "key": "manufacturer_name"},
            "description":              {"visible": False},
            "updated_at":               {"label": "Updated At", "visible": False},
            "created_by_detail.name":   {"label": "Created By", "visible": False},
            "updated_by_detail.name":   {"label": "Updated By", "visible": False},
        },
    )


_build()
