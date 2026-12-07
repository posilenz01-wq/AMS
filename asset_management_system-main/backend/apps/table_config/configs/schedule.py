"""
Schedule table configuration.

Imported (side-effect) from TableConfigConfig.ready().

Column key format for FK fields: <field>_detail.<leaf>
visible_by_default uses bare field names (field_path = field.name for root fields).
"""
from django.apps import apps

from apps.table_config.services.model_generator import ModelTableConfigGenerator


def _build():
    Schedule = apps.get_model("schedule", "Schedule")
    from apps.schedule.models import ScheduleStatus, TrackingType

    def _opts(choices):
        return [{"label": str(label), "value": value} for value, label in choices]

    ModelTableConfigGenerator.generate_and_register(
        model_class=Schedule,
        name="schedule",
        label="Schedule",

        # -----------------------------------------------------------------------
        # Fields to skip on the root model (additive to global defaults:
        # id, company, is_deleted, lft, rght, tree_id, level, custom_fields, history)
        # -----------------------------------------------------------------------
        exclude_fields={
            "execution_before",
            "reminder_before",
        },

        # -----------------------------------------------------------------------
        # FK display leaf overrides.
        # Asset has no `name` column — display asset_name instead.
        # -----------------------------------------------------------------------
        fk_display_fields={
            "asset": "asset_name",
            "location": "location_hierarchy",
        },

        # -----------------------------------------------------------------------
        # Filter configurations for runtime filtering.
        # -----------------------------------------------------------------------
        filter_config_overrides={
            "name":       {"operators": ["icontains"]},
            "status": {
                "operators": ["exact"],
                "multiple": False,
                "options": _opts(ScheduleStatus.choices),
                "label_key": "label",
                "value_key": "value",
            },
            "tracking_type": {
                "operators": ["exact"],
                "multiple": False,
                "options": _opts(TrackingType.choices),
                "label_key": "label",
                "value_key": "value",
            },
            "frequency":   {"operators": ["exact", "gte", "lte"]},
            "start_date":  {"operators": ["gte", "lte", "exact"]},
            "end_date":    {"operators": ["gte", "lte", "exact"]},
            "created_at":  {"operators": ["gte", "lte", "exact"]},
            "updated_at":  {"operators": ["gte", "lte", "exact"]},
        },

        # -----------------------------------------------------------------------
        # Columns visible on the initial table load (all others hidden by default).
        # -----------------------------------------------------------------------
        visible_by_default={
            "name",
            "activity_type",
            "asset",
            "location",
            "status",
            "start_date",
            "end_date",
            "frequency",
            "user_group",
            "movement_tracking_required",
            "tracking_type",
            "created_at",
        },

        # -----------------------------------------------------------------------
        # cell_type overrides.
        # -----------------------------------------------------------------------
        cell_type_overrides={
            "status":        "badge",
            "tracking_type": "badge",
            "start_date":    "date",
            "end_date":      "date",
            "created_at":    "date",
            "updated_at":    "date",
        },

        # -----------------------------------------------------------------------
        # Post-generation column patches — keyed by the generated column key.
        # -----------------------------------------------------------------------
        column_patches={
            "name":                          {"label": "Name",               "order": 10,  "width": 200},
            "activity_type_detail.name":     {"label": "Activity Type",      "order": 20,  "width": 160},
            "asset_detail.asset_name":       {"label": "Asset",              "order": 30,  "width": 180},
            "location_detail.location_hierarchy": {"label": "Location",       "order": 40,  "width": 160},
            "status":                        {"label": "Status",             "order": 50,  "width": 120},
            "start_date":                    {"label": "Start Date",         "order": 60,  "width": 140},
            "end_date":                      {"label": "End Date",           "order": 70,  "width": 140},
            "frequency":                     {"label": "Frequency (days)",   "order": 80,  "width": 140},
            "user_group_detail.name":        {"label": "User Group",         "order": 90,  "width": 150},
            "movement_tracking_required":    {"label": "Movement Tracking",  "order": 95,  "width": 150},
            "tracking_type":                 {"label": "Tracking Type",      "order": 96,  "width": 140},
            "created_at":                    {"label": "Created At",         "order": 100, "width": 140},
            "description":                   {"label": "Description",        "order": 110, "width": 200, "visible": False},
            "cost_template_detail.name":     {"label": "Cost Template",      "order": 120, "width": 160, "visible": False},
            "checklist_template_detail.name":{"label": "Checklist Template", "order": 130, "width": 180, "visible": False},
            "updated_at":                    {"label": "Updated At",         "order": 140, "width": 140, "visible": False},
            "created_by_detail.name":        {"label": "Created By",         "order": 150, "width": 150, "visible": False},
            "updated_by_detail.name":        {"label": "Updated By",         "order": 160, "width": 150, "visible": False},
        },

        extra_cf_injections=[],
    )


_build()
