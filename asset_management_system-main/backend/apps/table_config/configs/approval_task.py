"""
Approval Task table configuration.

Imported (side-effect) from TableConfigConfig.ready().

Column key format for FK fields: <field>_detail.<leaf>
visible_by_default uses bare field names (field_path = field.name for root fields).

Notes:
- `approval_level` FK is excluded; a flat RuntimeFieldConfig for the level number
  is added instead to avoid needing an ApprovalLevel dropdown endpoint.
- The workflow_transaction FK is excluded; cross-relation fields (transaction_id,
  form name, category, event_type) are exposed via RuntimeFieldConfig so they can
  be sorted/filtered via ORM traversal paths.
- `is_current` is an internal flag — hidden but retained for potential power-user use.
"""
from django.apps import apps

from apps.table_config.resolvers import RuntimeFieldConfig
from apps.table_config.services.model_generator import ModelTableConfigGenerator


def _build():
    ApprovalTask = apps.get_model("workflows", "ApprovalTask")

    ModelTableConfigGenerator.generate_and_register(
        model_class=ApprovalTask,
        name="approval_task",
        label="Approval Tasks",

        # -----------------------------------------------------------------------
        # Fields to skip on the root model (additive to global defaults:
        # id, company, is_deleted, custom_fields, history)
        # -----------------------------------------------------------------------
        exclude_fields={
            "approval_level",       # FK — replaced by flat RuntimeFieldConfig below
            "workflow_transaction",  # FK — replaced by cross-relation RuntimeFieldConfigs below
            "is_current",            # internal flag — hidden
        },

        # -----------------------------------------------------------------------
        # Columns visible on the initial table load (all others hidden by default).
        # -----------------------------------------------------------------------
        visible_by_default={
            "status",
            "assigned_to_user",
            "assigned_to_role",
            "assigned_date",
            "due_date",
        },

        # -----------------------------------------------------------------------
        # cell_type overrides.
        # -----------------------------------------------------------------------
        cell_type_overrides={
            "status": "badge",
        },

        # -----------------------------------------------------------------------
        # filter_config overrides for CharField-with-choices fields.
        # -----------------------------------------------------------------------
        filter_config_overrides={
            "status": {
                "options": [
                    {"label": "Pending",    "value": "pending"},
                    {"label": "Approved",   "value": "approved"},
                    {"label": "Rejected",   "value": "rejected"},
                    {"label": "Delegated",  "value": "delegated"},
                    {"label": "Escalated",  "value": "escalated"},
                    {"label": "Cancelled",  "value": "cancelled"},
                    {"label": "Skipped",    "value": "skipped"},
                ],
            },
        },

        # -----------------------------------------------------------------------
        # Post-generation column patches — keyed by the generated column key.
        # -----------------------------------------------------------------------
        column_patches={
            "assigned_to_user_detail.name": {"label": "Assigned To"},
            "completed_by_detail.name":     {"label": "Completed By", "visible": False},
            "comments":                     {"visible": False},
            "completed_date":               {"visible": False},
            "updated_at":                   {"label": "Updated At",   "visible": False},
            "created_by_detail.name":       {"label": "Created By",   "visible": False},
            "updated_by_detail.name":       {"label": "Updated By",   "visible": False},
        },

        # -----------------------------------------------------------------------
        # Extra columns for cross-relation and computed fields.
        # -----------------------------------------------------------------------
        extra_columns=[
            # --- Transaction-level fields (from workflow_transaction FK) -------
            RuntimeFieldConfig(
                key="workflow_transaction.transaction_id",
                label="Transaction ID",
                order=5,
                cell_type="textbox",
                sort_key="workflow_transaction__transaction_id",
                filter_key="workflow_transaction__transaction_id",
                filter_type="text",
                filter_config={"operators": ["icontains", "exact"]},
                visible=True,
                width=160,
            ),
            RuntimeFieldConfig(
                key="workflow_transaction.form_name",
                label="Workflow Template",
                order=10,
                cell_type="textbox",
                sort_key="workflow_transaction__workflow_template__name",
                filter_key="workflow_transaction__workflow_template__name",
                filter_type="text",
                filter_config={"operators": ["icontains"]},
                visible=True,
                width=200,
            ),
            RuntimeFieldConfig(
                key="workflow_transaction.name",
                label="Transaction Name",
                order=12,
                cell_type="textbox",
                sort_key="",        # form_data JSON — not ORM-sortable
                filter_key="",      # form_data JSON — not ORM-filterable
                filter_type="text",
                visible=True,
                width=200,
            ),
            RuntimeFieldConfig(
                key="workflow_transaction.category",
                label="Category",
                order=14,
                cell_type="textbox",
                sort_key="workflow_transaction__workflow_template__entity_type",
                filter_key="workflow_transaction__workflow_template__entity_type",
                filter_type="select",
                filter_config={
                    "options": [
                        {"label": "Asset",      "value": "asset"},
                        {"label": "Location",   "value": "location"},
                        {"label": "User",       "value": "user"},
                        {"label": "Transfer",   "value": "transfer"},
                        {"label": "Disposal",   "value": "disposal"},
                        {"label": "Schedule",   "value": "schedule"},
                        {"label": "Activity",   "value": "activity"},
                        {"label": "Audit",      "value": "audit"},
                        {"label": "Department", "value": "department"},
                    ],
                },
                visible=False,
                width=160,
            ),
            RuntimeFieldConfig(
                key="workflow_transaction.event_type",
                label="Event Type",
                order=16,
                cell_type="textbox",
                sort_key="workflow_transaction__workflow_template__event_type",
                filter_key="workflow_transaction__workflow_template__event_type",
                filter_type="select",
                filter_config={
                    "options": [
                        {"label": "Create",   "value": "create"},
                        {"label": "Update",   "value": "update"},
                        {"label": "Delete",   "value": "delete"},
                        {"label": "Transfer", "value": "transfer"},
                        {"label": "Disposal", "value": "disposal"},
                        {"label": "Audit",    "value": "audit"},
                    ],
                },
                visible=False,
                width=160,
            ),
            # --- Approval level number (flat, avoids ApprovalLevel dropdown) --
            RuntimeFieldConfig(
                key="approval_level_number",
                label="Approval Level",
                order=18,
                cell_type="number",
                sort_key="approval_level__level",
                filter_key="approval_level__level",
                filter_type="number",
                filter_config={"operators": ["exact", "gte", "lte"]},
                visible=False,
                width=140,
            ),
        ],
    )


_build()
