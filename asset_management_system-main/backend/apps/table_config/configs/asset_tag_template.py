"""
Asset Tag Template table configuration.

Imported (side-effect) from TableConfigConfig.ready().
"""

from django.apps import apps

from apps.table_config.registry import ColumnConfig
from apps.table_config.services.model_generator import (
    ModelTableConfigGenerator,
)


def _build():
    AssetTagTemplate = apps.get_model(
        "asset_tag_template",
        "AssetTagTemplate",
    )

    ModelTableConfigGenerator.generate_and_register(
        model_class=AssetTagTemplate,

        name="asset_tag_template",

        label="Asset Tag Template",

        # Extra fields to exclude
        exclude_fields={"label_width", "label_height"},

        # Columns visible by default
        visible_by_default={
            "name",
            "template_type_display",
            "is_default",
            "is_active",
            "created_at",
        },

        # template_type_display isn't a model field — it's a SerializerMethodField
        # derived from the related `elements` (barcode/qrcode/text/image), since
        # a template can hold any number of any type and no longer has a single
        # "template_type" column to introspect.
        extra_columns=[
            ColumnConfig(
                key="template_type_display",
                label="Template Type",
                order=35,  # right after "name" (order 30)
                cell_type="badge",
            ),
        ],

        # Customize generated columns
        column_patches={
            "name": {
                "label": "Template Name",
                "filter_key": "",
            },
            "is_default": {
                "label": "Default",
            },
            "is_active": {
                "label": "Status",
            },
            "created_at": {
                "label": "Created At",
                # Pushed past every other column (highest auto-generated
                # order is 200 for is_active) so it renders last.
                "order": 210,
            },
            "updated_at": {
                "label": "Updated At",
                "visible": False,
            },
        },
    )


_build()