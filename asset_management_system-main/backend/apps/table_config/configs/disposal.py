"""
Asset Disposal table configuration.

Model: AssetDisposalRequestDetail
Imported (side-effect) from TableConfigConfig.ready().

Column key format:
  - Root direct:  <field>
  - Root FK:      <field>_detail.<leaf>
  - Sub-model:    <related_name>_detail.<field>  (direct)
                  <related_name>_detail.<fk_field>_detail.<leaf>  (FK inside sub-model)

visible_by_default uses field_path:
  - "field_name"               for root fields
  - "related_name.field_name"  for sub-model fields
"""
from django.apps import apps

from apps.table_config.services.model_generator import ModelTableConfigGenerator


def _build():
    AssetDisposalRequestDetail = apps.get_model("disposals", "AssetDisposalRequestDetail")

    ModelTableConfigGenerator.generate_and_register(
        model_class=AssetDisposalRequestDetail,
        name="asset_disposal",
        label="Asset Disposal",

        # -----------------------------------------------------------------------
        # Fields to skip on the root model (additive to global defaults:
        # id, company, is_deleted, created_by, updated_by, custom_fields, history)
        # Moved to sub_models so they are expanded one level deep instead.
        # -----------------------------------------------------------------------
        exclude_fields={
            "asset_disposal_request",
            "asset",
        },

        # -----------------------------------------------------------------------
        # Sub-models — one level deep.
        # include_fields is a whitelist; when set it bypasses _GLOBAL_EXCLUDE.
        # -----------------------------------------------------------------------
        sub_models={
            "asset_disposal_request": {
                "relation": "o2o",
                "include_fields": {
                    "status",
                    "created_at",
                    "created_by",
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
                    "location",
                    "department",
                },
            },
        },

        # -----------------------------------------------------------------------
        # FK display leaf overrides.
        # Location nested inside the asset sub-model — show full hierarchy path.
        # -----------------------------------------------------------------------
        fk_display_fields={
            "asset.location": "location_hierarchy",
        },

        # -----------------------------------------------------------------------
        # cell_type overrides — keyed by field_path.
        # -----------------------------------------------------------------------
        cell_type_overrides={
            "asset_disposal_request.status": "badge",
        },

        # -----------------------------------------------------------------------
        # Columns visible on the initial table load (all others hidden by default).
        # Matches the original TableView headerDetails column set exactly:
        #   Asset Tag → Asset Name → Category → Location → Department →
        #   Disposal Reason → Requested By → Disposal Date → Status
        # -----------------------------------------------------------------------
        visible_by_default={
            # Asset identity — shown first
            "asset.asset_tag",
            "asset.asset_name",
            "asset.asset_category",
            "asset.location",
            "asset.department",
            # Disposal details
            "reason",
            "disposal_date",
            # Request meta
            "asset_disposal_request.created_by",
            "asset_disposal_request.status",
        },

        # -----------------------------------------------------------------------
        # Post-generation column patches — keyed by the generated column key.
        # `order` controls the column position (ascending = left to right).
        # -----------------------------------------------------------------------
        column_patches={
            # ── Asset identity columns — leftmost ────────────────────────────
            "asset_detail.asset_tag":                   {"label": "Asset Tag",    "order": 10},
            "asset_detail.asset_name":                  {"label": "Asset Name",   "order": 20},
            "asset_detail.asset_category_detail.name":  {"label": "Category",     "order": 30},
            "asset_detail.location_detail.location_hierarchy":        {"label": "Location",     "order": 40},
            "asset_detail.department_detail.name":      {"label": "Department",   "order": 50},

            # ── Disposal details ─────────────────────────────────────────────
            "reason":                                   {"label": "Disposal Reason", "order": 60},
            "asset_disposal_request_detail.created_by_detail.name": {
                "label": "Requested By", "order": 70,
            },
            "disposal_date":                            {"label": "Date of Disposal", "order": 80},
            "asset_disposal_request_detail.status":     {"label": "Request Status",   "order": 90},
            "asset_disposal_request_detail.created_at": {"label": "Request Date",     "order": 100},

            # ── Hidden by default — available via ⚙ gear icon ────────────────
            "sold_value":                            {"label": "Sold Value",         "order": 110, "visible": False},
            "calculated_depreciation_value":         {"label": "Depreciation Value", "order": 120, "visible": False},
            "comments":                              {"order": 130, "visible": False},
            "asset_detail.serial_number":            {"label": "Serial Number",      "order": 140, "visible": False},
            "asset_detail.purchase_value":           {"label": "Purchase Value",     "order": 150, "visible": False},
        },

        extra_cf_injections=[
            {
                "content_type_label": "disposals.assetdisposalrequest",
                "orm_prefix": "asset_disposal_request__",
                "key_prefix": "asset_disposal_request_detail.",
            },
        ],
    )


_build()