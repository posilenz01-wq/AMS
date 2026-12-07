"""
User table configuration.

Imported (side-effect) from TableConfigConfig.ready().

Column key format for FK fields: <field>_detail.<leaf>
visible_by_default uses bare field names (field_path = field.name for root fields).
"""
from django.apps import apps

from apps.table_config.registry import ColumnConfig
from apps.table_config.services.model_generator import ModelTableConfigGenerator


def _build():
    User = apps.get_model("users", "User")

    ModelTableConfigGenerator.generate_and_register(
        model_class=User,
        name="user",
        label="User",

        # -----------------------------------------------------------------------
        # Fields to skip on the root model (additive to global defaults:
        # id, company, is_deleted, custom_fields, history)
        # -----------------------------------------------------------------------
        exclude_fields={
            "password",
            "is_superuser",
            "is_staff",
            "groups",
            "user_permissions",
            "date_joined",
            "username",
            "auth0_user_id",
            "idp_reference",
            "auth0_invitation_id",
        },

        # -----------------------------------------------------------------------
        # Columns visible on the initial table load (all others hidden by default).
        # -----------------------------------------------------------------------
        visible_by_default={
            "first_name",
            "last_name",
            "email",
            "position",
            "has_app_access",
            "last_login",
            "created_at",
        },

        # -----------------------------------------------------------------------
        # Post-generation column patches — keyed by the generated column key.
        # -----------------------------------------------------------------------
        column_patches={
            "employee_id":            {"label": "Employee ID", "visible": False},
            "phone_number":           {"label": "Phone Number", "visible": False},
            "updated_at":             {"label": "Updated At", "visible": False},
            "invitation_sent_at":     {"label": "Invitation Sent At", "visible": False},
            "invitation_accepted_at": {"label": "Invitation Accepted At", "visible": False},
            "has_app_access":         {"label": "Application Access"},
            # Generated first (order 10); place it after Application Access (100).
            "last_login":             {"label": "Last Login", "cell_type": "datetime", "order": 105, "width": 180},
        },

        # -----------------------------------------------------------------------
        # Extra columns not derivable from model introspection.
        # role is a reverse O2M relation (UserRoleAssignment), not a direct FK.
        # -----------------------------------------------------------------------
        extra_columns=[
            ColumnConfig(
                key="role_detail.name",
                label="Role",
                order=45,           # after position (order ~40), before created_at
                cell_type="textbox",
                sort_key="",        # O2M — sorting would produce duplicate rows
                filter_key="role_assignments__role__name",
                filter_type="text",
                filter_config={"operators": ["icontains", "exact"]},
                visible=True,
                width=150,
                relation_type="o2m",
            ),
        ],
    )


_build()
