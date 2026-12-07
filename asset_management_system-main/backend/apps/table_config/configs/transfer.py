"""
Asset Transfer table configuration.

Model: AssetTransferRequestDetail
Imported (side-effect) from TableConfigConfig.ready().

Column key format:
  - Root FK:     <field>_detail.<leaf>
  - Sub-model:   <related_name>_detail.<field>  (direct)
                 <related_name>_detail.<fk_field>_detail.<leaf>  (FK inside sub-model)

visible_by_default uses field_path:
  - "field_name"             for root fields
  - "related_name.field_name"  for sub-model fields
"""
from django.apps import apps

from apps.table_config.services.model_generator import ModelTableConfigGenerator


def _build():
    AssetTransferRequestDetail = apps.get_model("transfers", "AssetTransferRequestDetail")

    ModelTableConfigGenerator.generate_and_register(
        model_class=AssetTransferRequestDetail,
        name="asset_transfer",
        label="Asset Transfer",

        # -----------------------------------------------------------------------
        # Fields to skip on the root model (additive to global defaults:
        # id, company, is_deleted, created_by, updated_by, custom_fields, history)
        # Moved to sub_models so they are expanded one level deep instead.
        # -----------------------------------------------------------------------
        exclude_fields={
            "transfer_request",
            "asset",
        },

        # -----------------------------------------------------------------------
        # Sub-models — one level deep.
        # include_fields is a whitelist; when set it bypasses _GLOBAL_EXCLUDE.
        # -----------------------------------------------------------------------
        sub_models={
            "transfer_request": {
                "relation": "o2o",
                "include_fields": {
                    "status",
                    "reason",
                    "to_location",
                    "target_custodian",
                    "target_department",
                    "transfer_cost",
                    "comments",
                    "created_at",
                    "completed_at",
                },
            },
            "asset": {
                "relation": "o2o",
                "include_fields": {
                    "asset_tag",
                    "asset_name",
                    "serial_number",
                    "purchase_value",
                    "asset_category",
                    "asset_status",
                    "location",
                    "department",
                },
            },
        },

        # -----------------------------------------------------------------------
        # FK display leaf overrides.
        # All three location FKs (root + two sub-model) show full hierarchy path.
        # -----------------------------------------------------------------------
        fk_display_fields={
            "from_location": "location_hierarchy",
            "transfer_request.to_location": "location_hierarchy",
            "asset.location": "location_hierarchy",
        },

        # -----------------------------------------------------------------------
        # cell_type overrides — keyed by field_path.
        # -----------------------------------------------------------------------
        cell_type_overrides={
            "transfer_request.status":     "badge",
            "asset.asset_status":          "badge",
        },

        # -----------------------------------------------------------------------
        # Columns visible on the initial table load (all others hidden by default).
        # -----------------------------------------------------------------------
        visible_by_default={
            # Asset identity
            "asset.asset_tag",
            "asset.asset_name",
            "asset.asset_category",
            "asset.asset_status",
            # Source
            "from_location",
            "current_custodian",
            "current_department",
            # Destination
            "transfer_request.to_location",
            "transfer_request.target_custodian",
            "transfer_request.target_department",
            # Request meta
            "transfer_request.status",
            "transfer_request.created_at",
        },

        # -----------------------------------------------------------------------
        # Post-generation column patches — keyed by the generated column key.
        # -----------------------------------------------------------------------
        column_patches={
            # Root FK columns — source side
            "from_location_detail.location_hierarchy":     {"label": "Source Location"},
            "current_custodian_detail.name": {"label": "Source Custodian"},
            "current_department_detail.name": {"label": "Source Department"},

            # Transfer request sub-model direct fields
            "transfer_request_detail.status":       {"label": "Transfer Status"},
            "transfer_request_detail.reason":       {"label": "Reason", "visible": False},
            "transfer_request_detail.comments":     {"label": "Comments", "visible": False},
            "transfer_request_detail.transfer_cost": {"label": "Transfer Cost", "visible": False},
            "transfer_request_detail.created_at":   {"label": "Request Date"},
            "transfer_request_detail.completed_at": {"label": "Completed Date", "visible": False},

            # Transfer request sub-model FK columns — destination side
            "transfer_request_detail.to_location_detail.location_hierarchy":      {"label": "Destination Location"},
            "transfer_request_detail.target_custodian_detail.name":  {"label": "Destination Custodian"},
            "transfer_request_detail.target_department_detail.name": {"label": "Destination Department"},

            # Asset sub-model direct fields
            "asset_detail.asset_tag":      {"label": "Asset Tag"},
            "asset_detail.asset_name":     {"label": "Asset Name"},
            "asset_detail.serial_number":  {"label": "Serial Number", "visible": False},
            "asset_detail.purchase_value": {"label": "Purchase Value", "visible": False},

            # Asset sub-model FK columns
            "asset_detail.asset_category_detail.name": {"label": "Category"},
            "asset_detail.asset_status_detail.name":   {"label": "Asset Status"},
            "asset_detail.location_detail.location_hierarchy": {"label": "Asset Location", "visible": False},
            "asset_detail.department_detail.name":     {"label": "Asset Department", "visible": False},
        },
        extra_cf_injections=[
            {
                "content_type_label": "transfers.assettransferrequest",
                "orm_prefix": "transfer_request__",
                "key_prefix": "transfer_request_detail.",
            },
        ],
    )


_build()
