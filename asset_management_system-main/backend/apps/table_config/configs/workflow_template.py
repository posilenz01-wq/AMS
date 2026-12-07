"""
Workflow Template table configuration.

Imported (side-effect) from TableConfigConfig.ready().

Column key format for FK fields: <field>_detail.<leaf>
visible_by_default uses bare field names (field_path = field.name for root fields).
"""
from django.apps import apps

from apps.table_config.services.model_generator import ModelTableConfigGenerator


def _build():
    WorkflowTemplate = apps.get_model("workflows", "WorkflowTemplate")

    ModelTableConfigGenerator.generate_and_register(
        model_class=WorkflowTemplate,
        name="workflow_template",
        label="Workflow Templates",

        # -----------------------------------------------------------------------
        # Fields to skip on the root model (additive to global defaults:
        # id, company, is_deleted, custom_fields, history)
        # -----------------------------------------------------------------------
        exclude_fields={
            "is_system_template",
            "parent_template",
            "version",
        },

        # -----------------------------------------------------------------------
        # Columns visible on the initial table load (all others hidden by default).
        # -----------------------------------------------------------------------
        visible_by_default={
            "name",
            "event_type",
            "entity_type",
            "priority",
            "created_at",
        },

        # -----------------------------------------------------------------------
        # cell_type overrides.
        # -----------------------------------------------------------------------
        cell_type_overrides={
            "priority":  "badge",
        },

        # -----------------------------------------------------------------------
        # filter_config overrides for CharField-with-choices fields.
        # Provides static option lists so the frontend renders a select widget.
        # -----------------------------------------------------------------------
        filter_config_overrides={
            "event_type": {
                "options": [
                    {"label": "Create", "value": "create"},
                    {"label": "Update", "value": "update"},
                    {"label": "Delete", "value": "delete"},
                    {"label": "Transfer", "value": "transfer"},
                    {"label": "Disposal", "value": "disposal"},
                    {"label": "Audit",    "value": "audit"},
                ],
            },
            "entity_type": {
                "options": [
                    {"label": "Asset",        "value": "asset"},
                    {"label": "Location",     "value": "location"},
                    {"label": "User",         "value": "user"},
                    {"label": "Transfer",     "value": "transfer"},
                    {"label": "Disposal",     "value": "disposal"},
                    {"label": "Schedule",     "value": "schedule"},
                    {"label": "Activity",     "value": "activity"},
                    {"label": "Audit",        "value": "audit"},
                    {"label": "Department",   "value": "department"},
                ],
            },
        },

        # -----------------------------------------------------------------------
        # Post-generation column patches — keyed by the generated column key.
        # -----------------------------------------------------------------------
        column_patches={
            "created_by_detail.name": {"label": "Created By", "visible": False},
            "updated_by_detail.name": {"label": "Updated By", "visible": False},
            "updated_at":             {"label": "Updated At", "visible": False},
            "description":            {"visible": False},
        },
    )


_build()
