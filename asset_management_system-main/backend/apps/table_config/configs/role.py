"""
Role table configuration.

Imported (side-effect) from TableConfigConfig.ready().

Column key format for FK fields: <field>_detail.<leaf>
visible_by_default uses bare field names (field_path = field.name for root fields).
"""
from django.apps import apps

from apps.table_config.services.model_generator import ModelTableConfigGenerator


def _build():
    Role = apps.get_model("users", "Role")

    ModelTableConfigGenerator.generate_and_register(
        model_class=Role,
        name="role",
        label="Role",

        # -----------------------------------------------------------------------
        # Fields to skip on the root model (additive to global defaults:
        # id, company, is_deleted, custom_fields, history)
        # -----------------------------------------------------------------------
        exclude_fields={
            "is_active",
        },

        # -----------------------------------------------------------------------
        # Columns visible on the initial table load (all others hidden by default).
        # -----------------------------------------------------------------------
        visible_by_default={
            "name",
            "description",
            "role_type",
            "is_system_role",
            "created_at",
        },

        # -----------------------------------------------------------------------
        # Post-generation column patches — keyed by the generated column key.
        # -----------------------------------------------------------------------
        column_patches={
            "role_type":              {"label": "Role Type"},
            "is_system_role":         {"label": "System Role"},
            "updated_at":             {"label": "Updated At", "visible": False},
            "created_by_detail.name": {"label": "Created By", "visible": False},
            "updated_by_detail.name": {"label": "Updated By", "visible": False},
        },
    )


_build()
