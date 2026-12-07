"""
Activity table configuration.

Imported (side-effect) from TableConfigConfig.ready().

Column key format for FK fields: <field>_detail.<leaf>
visible_by_default uses bare field names (field_path = field.name for root fields).
"""
from django.apps import apps

from apps.table_config.services.model_generator import ModelTableConfigGenerator


def _build():
    Activity = apps.get_model("schedule", "Activity")
    from apps.schedule.models import ActivityStatus

    def _opts(choices):
        return [{"label": str(label), "value": value} for value, label in choices]

    ModelTableConfigGenerator.generate_and_register(
        model_class=Activity,
        name="activity",
        label="Activity",

        # -----------------------------------------------------------------------
        # Fields to skip on the root model (additive to global defaults:
        # id, company, is_deleted, lft, rght, tree_id, level, custom_fields, history)
        # -----------------------------------------------------------------------
        exclude_fields={
            "pause_date",
            "resume_date",
            "total_paused_duration",
            "movement_tracking_required",
            "tracking_type",
            "generation_date",
            "vehicle",
            "expected_return_location",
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
            "task_id": {"operators": ["icontains"]},
            "status": {
                "operators": ["exact"],
                "multiple": False,
                "options": _opts(ActivityStatus.choices),
                "label_key": "label",
                "value_key": "value",
            },
            "due_date":       {"operators": ["gte", "lte", "exact"]},
            "start_date":     {"operators": ["gte", "lte", "exact"]},
            "completion_date":{"operators": ["gte", "lte", "exact"]},
            "created_at":     {"operators": ["gte", "lte", "exact"]},
            "updated_at":     {"operators": ["gte", "lte", "exact"]},
        },

        # -----------------------------------------------------------------------
        # Columns visible on the initial table load (all others hidden by default).
        # -----------------------------------------------------------------------
        visible_by_default={
            "task_id",
            "activity_type",
            "asset",
            "location",
            "user_group",
            "status",
            "due_date",
            "is_one_off",
            "schedule",
            "created_at",
        },

        # -----------------------------------------------------------------------
        # cell_type overrides.
        # -----------------------------------------------------------------------
        cell_type_overrides={
            "status":          "badge",
            "due_date":        "date",
            "start_date":      "date",
            "completion_date": "date",
            "created_at":      "date",
            "updated_at":      "date",
        },

        # -----------------------------------------------------------------------
        # Post-generation column patches — keyed by the generated column key.
        # -----------------------------------------------------------------------
        column_patches={
            "task_id":                       {"label": "Task ID",            "order": 10,  "width": 160},
            "activity_type_detail.name":     {"label": "Activity Type",      "order": 20,  "width": 160},
            "asset_detail.asset_name":       {"label": "Asset",              "order": 30,  "width": 180},
            "location_detail.location_hierarchy": {"label": "Location",       "order": 40,  "width": 160},
            "user_group_detail.name":        {"label": "User Group",         "order": 50,  "width": 150},
            "status":                        {"label": "Status",             "order": 60,  "width": 120},
            "due_date":                      {"label": "Due Date",           "order": 70,  "width": 130},
            "is_one_off":                    {"label": "One Off",            "order": 80,  "width": 100},
            "schedule_detail.name":          {"label": "Schedule",           "order": 90,  "width": 160},
            "created_at":                    {"label": "Created At",         "order": 100, "width": 140},
            "assigned_user_detail.name":     {"label": "Assigned User",      "order": 110, "width": 150, "visible": False},
            "start_date":                    {"label": "Start Date",         "order": 120, "width": 140, "visible": False},
            "completion_date":               {"label": "Completion Date",    "order": 130, "width": 140, "visible": False},
            "cost_template_detail.name":     {"label": "Cost Template",      "order": 140, "width": 160, "visible": False},
            "checklist_template_detail.name":{"label": "Checklist Template", "order": 150, "width": 180, "visible": False},
            "comments":                      {"label": "Comments",           "order": 160, "width": 200, "visible": False},
            "time_taken":                    {"label": "Time Taken",         "order": 170, "width": 120, "visible": False},
            "updated_at":                    {"label": "Updated At",         "order": 180, "width": 140, "visible": False},
        },

        extra_cf_injections=[],
    )


_build()
