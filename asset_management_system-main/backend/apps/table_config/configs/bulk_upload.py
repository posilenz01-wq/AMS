"""
Bulk Upload table configuration.

Imported (side-effect) from TableConfigConfig.ready().

Column key format for FK fields: <field>_detail.<leaf>
visible_by_default uses bare field names (field_path = field.name for root fields).
"""
from django.apps import apps

from apps.table_config.registry import ColumnConfig
from apps.table_config.services.model_generator import ModelTableConfigGenerator


def _build():
    BulkUpload = apps.get_model("bulk_uploads", "BulkUpload")
    from apps.bulk_uploads.models import BulkUpload as BulkUploadModel

    def _opts(choices):
        return [{"label": str(label), "value": value} for value, label in choices]

    ModelTableConfigGenerator.generate_and_register(
        model_class=BulkUpload,
        name="bulk_upload",
        label="Bulk Upload",

        # -----------------------------------------------------------------------
        # Fields to skip on the root model (additive to global defaults:
        # id, company, is_deleted, custom_fields, history)
        # -----------------------------------------------------------------------
        exclude_fields={
            "file_path",
            "document",
            "data",
            "workflow_template_id",
        },

        # -----------------------------------------------------------------------
        # Filter configurations for runtime filtering.
        # -----------------------------------------------------------------------
        filter_config_overrides={
            "file_name":   {"operators": ["icontains"]},
            # status — mirrors the schedule module's status filter exactly:
            # single-select dropdown over the model's TextChoices. The runtime
            # backend resolves filter_type="select_choice" and registers a
            # CharInFilter under the bare key, which accepts a single value.
            "status": {
                "operators": ["exact"],
                "multiple": False,
                "options": _opts(BulkUploadModel.Status.choices),
                "label_key": "label",
                "value_key": "value",
            },
            "created_at": {"operators": ["gte", "lte", "exact"]},
            "updated_at": {"operators": ["gte", "lte", "exact"]},
        },

        # -----------------------------------------------------------------------
        # cell_type overrides.
        # -----------------------------------------------------------------------
        cell_type_overrides={
            "status":     "badge",
            "created_at": "date",
            "updated_at": "date",
        },

        # -----------------------------------------------------------------------
        # Columns visible on the initial table load (all others hidden by default).
        # -----------------------------------------------------------------------
        visible_by_default={
            "file_name",
            "entity_type",
            "status",
            "created_by",
            "created_at",
        },

        # -----------------------------------------------------------------------
        # Post-generation column patches — keyed by the generated column key.
        # `order` controls the column position (ascending = left to right).
        # -----------------------------------------------------------------------
        column_patches={
            "file_name":              {"label": "File Name",     "order": 10,  "width": 240},
            "entity_type":            {"label": "Entity",        "order": 20,  "width": 150, "sort_key": "", "filter_key": ""},
            "status":                 {"label": "Status",        "order": 30,  "width": 130},
            "created_by_detail.name": {"label": "Uploaded By",   "order": 40,  "width": 150},
            "created_at":             {"label": "Created At",    "order": 50,  "width": 160},
            "updated_at":             {"label": "Uploaded Date", "order": 60,  "width": 160},
            "updated_by_detail.name": {"label": "Updated By",    "order": 70,  "width": 150, "visible": False},
        },

        # -----------------------------------------------------------------------
        # Extra columns sourced from serializer fields that are not model fields.
        # success_count / failure_count / total_records are SerializerMethodFields
        # computed from instance.data['runs']; they are display-only — empty
        # sort_key / filter_key keeps them non-sortable / non-filterable.
        # -----------------------------------------------------------------------
        extra_columns=[
            ColumnConfig(
                key="failure_count",
                label="Error Count",
                order=80,
                cell_type="number",
                visible=True,
                width=130,
                relation_type="direct",
            ),
            ColumnConfig(
                key="success_count",
                label="Success Count",
                order=90,
                cell_type="number",
                visible=True,
                width=140,
                relation_type="direct",
            ),
            ColumnConfig(
                key="total_records",
                label="Total Records",
                order=100,
                cell_type="number",
                visible=True,
                width=140,
                relation_type="direct",
            ),
        ],
    )


_build()
