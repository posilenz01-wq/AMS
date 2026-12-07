"""
Asset table configuration.

All table config settings for the Asset model live here.
Imported (side-effect) from TableConfigConfig.ready().

To add a column:
  - Most fields → add to include_fields of the relevant sub_models entry, or
    remove from exclude_fields so the generator picks it up automatically.
  - Annotation / computed fields → add a ColumnConfig to extra_columns.

To change a label, width, or visibility:
  - column_patches: matches on the generated column key (e.g. "asset_status.name").

To change filter behaviour for a specific field:
  - filter_config_overrides: keyed by the field_path
    (field name for root fields, "related_name.field_name" for sub-model fields).
"""
from django.apps import apps

from apps.table_config.services.model_generator import ModelTableConfigGenerator


def _build():
    Asset = apps.get_model("assets", "Asset")

    ModelTableConfigGenerator.generate_and_register(
        model_class=Asset,
        name="asset",
        label="Asset Listing",

        # -----------------------------------------------------------------------
        # Fields to skip on the root model (additive to global defaults:
        # id, company, is_deleted, created_by, updated_by, custom_fields, history)
        # -----------------------------------------------------------------------
        exclude_fields={
            "accumulated_depreciation_opening_balance",
            "description",
            "assigned_to_email",
            "parent_asset",
            "updated_at",
            "asset_type",
        },

        # -----------------------------------------------------------------------
        # Sub-models — one level deep.
        # include_fields acts as a whitelist: only listed fields are generated.
        # -----------------------------------------------------------------------
        sub_models={
            "financial_info": {
                "relation": "o2o",
                "include_fields": {
                    "depreciation_rate",
                    "depreciation_start_date",
                    "depreciation_status",
                    "expected_date",
                    "residual_value",
                    "acc_depreciation",
                },
            },
            "purchase_info": {
        "relation": "o2o",
        "include_fields": {"vendor", "invoice_date", "invoice_number"},
            },
            "warranties": {
                "relation": "o2o",
                "include_fields": {
                    "warranty_from",
                    "warranty_to",
                    "warranty_vendor",
                    "amc_vendor",
                    "insurance_start_date",
                    "insurance_end_date",
                    "amc_start_date",
                    "amc_end_date",
                },
            },
        },

        # -----------------------------------------------------------------------
        # Columns visible on the initial table load (all others hidden by default).
        # -----------------------------------------------------------------------
        visible_by_default={
            "asset_name", "asset_tag", "serial_number",
            "asset_status", "asset_category",
            "location", "department",
            "purchase_value", "current_value", "purchase_date",
            "created_at", "created_by",
        },

        # -----------------------------------------------------------------------
        # Filter config overrides — keyed by field_path.
        # Return None in filter_config_overrides to use the auto-resolved default.
        # -----------------------------------------------------------------------
        filter_config_overrides={
            # EPC codes are exact identifiers; icontains would produce false positives.
            "rfid_epc_id": {"operators": ["exact"]},
        },

        # -----------------------------------------------------------------------
        # cell_type overrides — keyed by field_path.
        # All FK fields default to "textbox"; override specific ones here.
        # -----------------------------------------------------------------------
        cell_type_overrides={
            # asset_status renders as a badge (coloured chip) on the frontend.
            "asset_status": "badge",
        },

        # -----------------------------------------------------------------------
        # FK display leaf overrides.
        # Location has no useful `name`-only display — show full hierarchy path.
        # -----------------------------------------------------------------------
        fk_display_fields={
            "location": "location_hierarchy",
        },

        # -----------------------------------------------------------------------
        # Post-generation column patches — keyed by the generated column key.
        # Use to correct auto-generated labels, widths, or any ColumnConfig attr.
        # -----------------------------------------------------------------------
        column_patches={
            # Root FK columns — key format: <field>_detail.<leaf>
            "asset_status_detail.name":    {"label": "Status"},
            "asset_category_detail.name":  {"label": "Category"},
            "asset_condition_detail.name": {"label": "Condition", "visible": False},
            "location_detail.location_hierarchy": {"label": "Location", "width": 200},
            "department_detail.name":      {"label": "Department"},
            "assigned_to_detail.name":     {"label": "Assigned To", "visible": False},
            "manufacturer_detail.name":    {"label": "Manufacturer", "visible": False},
            "model_detail.name":           {"label": "Model", "visible": False},
            # Warranty FK sub-columns — verbose_name "AMC ..." → .title() → "Amc ..."
            "warranties_detail[*].warranty_vendor_detail.name": {"label": "Warranty Vendor"},
            "warranties_detail[*].amc_vendor_detail.name":      {"label": "AMC Vendor"},
            "warranties_detail[*].amc_start_date":              {"label": "AMC Start Date"},
            "warranties_detail[*].amc_end_date":                {"label": "AMC End Date"},
            # Financial info
            "financial_info_detail.acc_depreciation":           {"label": "Accumulated Depreciation"},
        },

        # -----------------------------------------------------------------------
        # Extra columns — annotation / computed fields the generator cannot derive.
        # Import ColumnConfig or RuntimeFieldConfig and add entries here.
        # -----------------------------------------------------------------------
        extra_columns=[
            # Example:
            # ColumnConfig(
            #     key="total_child_assets",
            #     label="Child Assets",
            #     order=9000,
            #     cell_type="number",
            #     sort_key="total_child_assets",
            #     filter_key="total_child_assets",
            #     filter_type="number",
            #     filter_config={"operators": ["exact", "gte", "lte"]},
            #     visible=False,
            #     relation_type="annotation",
            # ),
        ],
    )


_build()


