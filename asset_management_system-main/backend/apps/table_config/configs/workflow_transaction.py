"""
Workflow Transaction table configuration.

Imported (side-effect) from TableConfigConfig.ready().

Column key format for FK fields: <field>_detail.<leaf>
visible_by_default uses bare field names (field_path = field.name for root fields).

Notes:
- form_data / form_data_snapshot are JSONField blobs — excluded.
- reference_object_type / reference_object_id are deprecated string fields — excluded.
- ref_object_type / ref_object_id are the generic FK fields — excluded (non-textual).
- `name` is a computed value read from form_data at serializer level; exposed as a
  display-only RuntimeFieldConfig with no sort_key or filter_key.
"""
from django.apps import apps

from apps.table_config.registry import ColumnConfig
from apps.table_config.resolvers import RuntimeFieldConfig
from apps.table_config.services.model_generator import ModelTableConfigGenerator


def _build():
    WorkflowTransaction = apps.get_model("workflows", "WorkflowTransaction")

    ModelTableConfigGenerator.generate_and_register(
        model_class=WorkflowTransaction,
        name="workflow_transaction",
        label="Workflow Transactions",

        # -----------------------------------------------------------------------
        # Fields to skip on the root model (additive to global defaults:
        # id, company, is_deleted, custom_fields, history)
        # -----------------------------------------------------------------------
        exclude_fields={
            "form_data",
            "form_data_snapshot",
            "reference_object_type",
            "reference_object_id",
            "ref_object_type",
            "ref_object_id",
            "reference_object",     # GenericForeignKey virtual field — no column, no verbose_name
            "transaction_id",       # replaced by RuntimeFieldConfig below for explicit ordering
        },

        # -----------------------------------------------------------------------
        # Columns visible on the initial table load (all others hidden by default).
        # -----------------------------------------------------------------------
        visible_by_default={
            "workflow_template",
            "initiator",
            "status",
            "current_approval_level",
            "submission_date",
        },

        # -----------------------------------------------------------------------
        # cell_type overrides.
        # -----------------------------------------------------------------------
        cell_type_overrides={
            "status":                  "badge",
            "current_approval_level":  "number",
        },

        # -----------------------------------------------------------------------
        # filter_config overrides for CharField-with-choices fields.
        # -----------------------------------------------------------------------
        filter_config_overrides={
            "status": {
                "options": [
                    {"label": "Draft",       "value": "draft"},
                    {"label": "Pending",     "value": "pending"},
                    {"label": "In Progress", "value": "in_progress"},
                    {"label": "Approved",    "value": "approved"},
                    {"label": "Rejected",    "value": "rejected"},
                    {"label": "Cancelled",   "value": "cancelled"},
                    {"label": "Completed",   "value": "completed"},
                ],
            },
        },

        # -----------------------------------------------------------------------
        # Post-generation column patches — keyed by the generated column key.
        # -----------------------------------------------------------------------
        column_patches={
            "workflow_template_detail.name": {"label": "Workflow Template"},
            "initiator_detail.name":         {"label": "Initiated By"},
            "estimated_completion_date":     {"visible": False},
            "completion_date":               {"visible": False},
            "updated_at":                    {"label": "Updated At", "visible": False},
            "created_by_detail.name":        {"label": "Created By", "visible": False},
            "updated_by_detail.name":        {"label": "Updated By", "visible": False},
        },

        # -----------------------------------------------------------------------
        # Extra columns for fields that cannot be auto-generated.
        # transaction_id: explicit leading column.
        # name: computed from form_data — display only, no filter/sort.
        # -----------------------------------------------------------------------
        extra_columns=[
            RuntimeFieldConfig(
                key="transaction_id",
                label="Transaction ID",
                order=5,                    # before all auto-generated columns (which start at 10)
                cell_type="textbox",
                sort_key="transaction_id",
                filter_key="transaction_id",
                filter_type="text",
                filter_config={"operators": ["icontains", "exact"]},
                visible=True,
                width=160,
            ),
            RuntimeFieldConfig(
                key="name",
                label="Name",
                order=15,                   # after transaction_id, before workflow_template
                cell_type="textbox",
                sort_key="",                # form_data JSON — not ORM-sortable
                filter_key="",              # form_data JSON — not ORM-filterable
                filter_type="text",
                visible=True,
                width=220,
            ),
        ],
    )


_build()
