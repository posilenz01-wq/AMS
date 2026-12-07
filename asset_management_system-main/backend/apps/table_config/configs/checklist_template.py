"""
Checklist Template table configuration.

Imported (side-effect) from TableConfigConfig.ready().

Column key format for FK fields: <field>_detail.<leaf>
visible_by_default uses bare field names (field_path = field.name for root fields).
"""
from django.apps import apps

from apps.table_config.services.model_generator import ModelTableConfigGenerator


def _build():
    ChecklistTemplate = apps.get_model("schedule", "ChecklistTemplate")

    ModelTableConfigGenerator.generate_and_register(
        model_class=ChecklistTemplate,
        name="checklist_template",
        label="Checklist Template",

        # -----------------------------------------------------------------------
        # Columns visible on the initial table load (all others hidden by default).
        # -----------------------------------------------------------------------
        visible_by_default={
            "name",
            "created_at",
        },

        # -----------------------------------------------------------------------
        # Post-generation column patches — keyed by the generated column key.
        # -----------------------------------------------------------------------
        column_patches={
            "created_by_detail.name": {"label": "Created By", "visible": False},
            "updated_by_detail.name": {"label": "Updated By", "visible": False},
            "updated_at":             {"label": "Updated At", "visible": False},
        },
    )


_build()
