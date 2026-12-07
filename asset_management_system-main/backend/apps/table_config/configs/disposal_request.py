"""
Asset Disposal REQUEST table configuration (request header level).

Model: AssetDisposalRequest        registry name: "asset_disposal_request"
Imported (side-effect) from TableConfigConfig.ready().

Why a second disposal config: "asset_disposal" (disposal.py) is one row per ASSET LINE
(AssetDisposalRequestDetail). The dashboard / MCP metric engine aggregates REQUESTS, so it needs filters that
apply directly to AssetDisposalRequest. This config exposes the request's own columns, plus the asset lines as an
O2M sub-model ("details"), so a request matches when ANY of its lines matches (the runtime filter backend adds
.distinct() automatically for O2M filters). The request's custom fields are picked up natively (the model carries
CustomFieldModelMixin), no extra_cf_injections needed.

Used by the MCP metric tools only for now (apps/dashboard/services/table_filters.py); no list view is bound to it.
"""
from django.apps import apps

from apps.table_config.services.model_generator import ModelTableConfigGenerator


def _build():
    AssetDisposalRequest = apps.get_model("disposals", "AssetDisposalRequest")

    ModelTableConfigGenerator.generate_and_register(
        model_class=AssetDisposalRequest,
        name="asset_disposal_request",
        label="Asset Disposal Request",

        exclude_fields={
            "workflow_instance",
            "permit",
        },

        # Asset lines: one level deep, O2M (any line matching is enough).
        sub_models={
            "details": {
                "relation": "o2m",
                "include_fields": {
                    "asset",
                    "reason",
                    "disposal_date",
                    "sold_value",
                    "calculated_depreciation_value",
                },
            },
        },

        cell_type_overrides={
            "status": "badge",
        },

        visible_by_default={
            "status",
            "created_by",
            "created_at",
        },
    )


_build()
