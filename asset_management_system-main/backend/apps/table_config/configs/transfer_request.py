"""
Asset Transfer REQUEST table configuration (request header level).

Model: AssetTransferRequest        registry name: "asset_transfer_request"
Imported (side-effect) from TableConfigConfig.ready().

Why a second transfer config: "asset_transfer" (transfer.py) is one row per ASSET LINE
(AssetTransferRequestDetail). The dashboard / MCP metric engine aggregates REQUESTS, so it needs filters that
apply directly to AssetTransferRequest. This config exposes the request's own columns, plus the asset lines as
an O2M sub-model ("details"), so a request matches when ANY of its lines matches (the runtime filter backend adds
.distinct() automatically for O2M filters). The request's custom fields are picked up natively (the model carries
CustomFieldModelMixin), no extra_cf_injections needed.

Used by the MCP metric tools only for now (apps/dashboard/services/table_filters.py); no list view is bound to it.
"""
from django.apps import apps

from apps.table_config.services.model_generator import ModelTableConfigGenerator


def _build():
    AssetTransferRequest = apps.get_model("transfers", "AssetTransferRequest")

    ModelTableConfigGenerator.generate_and_register(
        model_class=AssetTransferRequest,
        name="asset_transfer_request",
        label="Asset Transfer Request",

        # Not filterable / not meaningful for metrics.
        exclude_fields={
            "workflow_instance",
            "permit",
            "movement_tracking_enabled",
            "tracking_type",
        },

        # Asset lines: one level deep, O2M (any line matching is enough).
        sub_models={
            "details": {
                "relation": "o2m",
                "include_fields": {
                    "asset",
                    "from_location",
                    "current_custodian",
                    "current_department",
                },
            },
        },

        fk_display_fields={
            "to_location": "location_hierarchy",
            "details.from_location": "location_hierarchy",
        },

        cell_type_overrides={
            "status": "badge",
        },

        visible_by_default={
            "status",
            "reason",
            "to_location",
            "target_custodian",
            "target_department",
            "created_at",
        },
    )


_build()
